from apps.ai.project_generator import ProjectRequest, generate_project

def test_generate_project():
    req = ProjectRequest(800, 2, ["living", "kitchen", "bedroom", "bathroom", "garage"])
    result = generate_project(req)
    assert result["project_id"] == "AUTO001"
    assert result["elements_created"] > 0
