from apps.mep.routing import route_pipe, route_duct

def test_route_pipe():
    path = route_pipe((0,0), (2,2))
    assert path[-1] == (2,2)
    assert len(path) > 1

def test_route_duct():
    path = route_duct((1,1), (3,3))
    assert path[-1] == (3,3)
    assert len(path) > 1
