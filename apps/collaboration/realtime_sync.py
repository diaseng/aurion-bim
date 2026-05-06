from apps.collaboration.change_stream import record_change

def apply_realtime_update(element_id, user, delta, central_model):
    # Apply delta to central_model
    if element_id in central_model:
        central_model[element_id].update(delta)
    else:
        central_model[element_id] = delta
    record_change("element_update", element_id, user, delta)
    return central_model

def broadcast_update(change_event, users):
    # Stub: In real system, would send to all users
    for user in users:
        pass  # send change_event to user
    return True
