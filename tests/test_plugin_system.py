from apps.plugins.plugin_registry import register_plugin, load_plugin, list_plugins

def test_register_plugin():
    plugin_data = {"name": "energy_plus_export", "version": "1.0", "entrypoint": "plugins.energy.export"}
    plugin = register_plugin(plugin_data)
    assert plugin.name == "energy_plus_export"

def test_load_plugin():
    register_plugin({"name": "test_plugin", "version": "0.1", "entrypoint": "plugins.test.entry"})
    plugin = load_plugin("test_plugin")
    assert plugin is not None
    assert plugin.name == "test_plugin"

def test_list_plugins():
    register_plugin({"name": "another_plugin", "version": "0.2", "entrypoint": "plugins.another.entry"})
    plugins = list_plugins()
    assert any(p["name"] == "another_plugin" for p in plugins)
