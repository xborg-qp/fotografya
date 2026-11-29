from pathlib import Path


def test_release_workflow_builds_both_platforms():
    text = Path(".github/workflows/release.yml").read_text()
    assert "windows-latest" in text and "ubuntu-latest" in text
    assert "Fotografya-windows.zip" in text and "Fotografya-linux.tar.gz" in text
    assert "bootstrap" in text and "pytest" in text

def test_readme_documents_no_python_requirement():
    text = Path("README.md").read_text().lower()
    assert "python" in text and "kurulum" in text

def test_release_workflow_strips_tests_from_whole_stage():
    text = Path(".github/workflows/release.yml").read_text()
    assert 'find "$STAGE" -type d -name tests -prune -exec rm -rf {} +' in text
    assert "-Path $stage -Recurse -Directory -Filter 'tests'" in text
