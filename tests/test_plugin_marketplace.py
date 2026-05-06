from apps.plugins.marketplace_core import publish_plugin, search_plugins, install_plugin

def test_publish_plugin():
    plugin_data = {"name": "plugin_example", "version": "1.0", "author": "dev", "entrypoint": "plugins.example"}
    plugin = publish_plugin(plugin_data)
    assert plugin.name == "plugin_example"

def test_search_plugins():
    publish_plugin({"name": "searchable_plugin", "version": "1.0", "author": "dev", "entrypoint": "plugins.searchable"})
    results = search_plugins("searchable")
    assert any(p["name"] == "searchable_plugin" for p in results)

def test_install_plugin():
    publish_plugin({"name": "installable_plugin", "version": "1.0", "author": "dev", "entrypoint": "plugins.installable"})
    assert install_plugin("installable_plugin")
