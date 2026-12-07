"""Verify that publishing consumes the artifacts validated by the full suite."""

import unittest
from pathlib import Path

from ruamel.yaml import YAML


WORKFLOWS = Path(__file__).resolve().parents[2] / ".github" / "workflows"


class PyPIReleaseTests(unittest.TestCase):
    def setUp(self):
        yaml = YAML(typ="safe")
        self.release = yaml.load((WORKFLOWS / "release.yml").read_text())
        self.suite = yaml.load((WORKFLOWS / "full-suite.yml").read_text())

    def test_publishing_is_an_explicit_tag_operation(self):
        self.assertEqual(set(self.release["on"]), {"workflow_dispatch"})
        publish_input = self.release["on"]["workflow_dispatch"]["inputs"]["publish"]
        self.assertEqual(publish_input["type"], "boolean")
        self.assertIs(publish_input["default"], False)
        self.assertEqual(self.release["permissions"], {"contents": "read"})
        jobs = self.release["jobs"]
        self.assertEqual(jobs["validate"]["needs"], "preflight")
        publish = jobs["publish"]
        self.assertEqual(publish["needs"], "validate")
        self.assertEqual(publish["if"], "inputs.publish && github.ref_type == 'tag'")
        self.assertEqual(publish["environment"], "pypi")
        self.assertEqual(publish["permissions"], {"id-token": "write"})
        self.assertEqual(len(publish["steps"]), 2)

    def test_publish_job_uploads_the_artifact_from_the_full_suite(self):
        validation = self.release["jobs"]["validate"]
        self.assertEqual(validation["uses"], "./.github/workflows/full-suite.yml")
        self.assertEqual(validation["with"], {"release-artifacts": True})

        steps = self.suite["jobs"]["validate"]["steps"]
        upload = steps[-1]
        self.assertEqual(upload["if"], "inputs.release-artifacts && matrix.python-version == '3.12'")
        self.assertTrue(upload["uses"].startswith("actions/upload-artifact@"))
        self.assertEqual(upload["with"]["path"], "dist/")
        self.assertEqual(upload["with"]["if-no-files-found"], "error")

        download, publish = self.release["jobs"]["publish"]["steps"]
        self.assertTrue(download["uses"].startswith("actions/download-artifact@"))
        self.assertEqual(download["with"], {"name": upload["with"]["name"], "path": "dist/"})
        self.assertTrue(publish["uses"].startswith("pypa/gh-action-pypi-publish@"))
        self.assertNotIn("with", publish)
