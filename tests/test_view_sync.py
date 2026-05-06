from apps.editor.view_sync import update_view_after_edit, broadcast_view_update

def test_update_view_after_edit():
    el = {"id": "W1"}
    update_view_after_edit(el)  # Should not raise

def test_broadcast_view_update():
    el = {"id": "W1"}
    users = ["u1", "u2"]
    broadcast_view_update(el, users)  # Should not raise
