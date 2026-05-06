from apps.project.comments import add_comment, list_comments

def test_add_and_list_comments():
    issue_id = "ISS001"
    add_comment(issue_id, user="alice", text="Initial comment")
    add_comment(issue_id, user="bob", text="Second comment")
    comments = list_comments(issue_id)
    assert len(comments) == 2
    assert comments[0]["user"] == "alice"
    assert comments[1]["user"] == "bob"
