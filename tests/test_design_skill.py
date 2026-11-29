from pathlib import Path

def test_frontend_design_skill_is_vendored_project_locally():
    skill = Path(".opencode/skills/frontend-design/SKILL.md")
    text = skill.read_text(encoding="utf-8")
    assert text.startswith("---")
    assert "name: frontend-design" in text
    assert "description:" in text
    assert Path(".opencode/skills/frontend-design/LICENSE.txt").is_file()
