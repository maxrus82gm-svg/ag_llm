"""Bundle the dependency-free blueprint editor into the existing local page."""
from pathlib import Path


# The editor bundle owns the graph. Bind only its two model-choice sites to
# the Studio session. Keep the unfiltered catalog for previously saved refs.
def _bind_model_choices(script: str) -> str:
    start = "    const picker = $('bpExecutor');"
    end = "    renderPortList(node); renderLinks(node);"
    default = "state.catalog.targets.find(t => t.selected"
    export = "window.UltraBlueprint = {open};"
    for marker in (start, end, default, export):
        if script.count(marker) != 1:
            raise ValueError(f"Blueprint model picker binding changed: {marker}")
    before, picker = script.split(start)
    picker, after = picker.split(end)
    picker = (start + picker).replace(
        "of state.catalog.targets)", "of choices)").replace(
        "!target(node.executor_ref)", "!choices.some(t => t.connection_id === node.executor_ref)").replace(
        "'Недоступно: ' + node.executor_ref", "'Вне списка: ' + node.executor_ref")
    script = before + "    renderExecutor(node);\n" + end + after
    helpers = """
  function modelChoices() {
    return state.catalog.targets.filter(item => apiModelVisible(item, 'blueprints'));
  }
  function renderExecutor(node) {
    const choices = modelChoices();
""" + picker + """
  }
  let catalogRequest = 0;
  async function refreshModels() {
    const request = ++catalogRequest;
    if (state.initializing && !state.initialized) await state.initializing;
    if (!state.catalog || request !== catalogRequest) return;
    const update = () => { const node = selectedNode(); if (node) renderExecutor(node); };
    update();
    if (apiSession.waiting) return;
    try {
      const fresh = await api('/ultra/blueprints/catalog');
      if (request !== catalogRequest) return;
      state.catalog = fresh;
      update();
    } catch (_) {
      if (request === catalogRequest) notice('Не удалось обновить список исполнителей.', true);
    }
  }
  window.UltraBlueprint = {open, refreshModels};"""
    return script.replace(default, "modelChoices().find(t => t.selected").replace(export, helpers)


def install_blueprint_ui(page: str) -> str:
    assets = Path(__file__).with_name("blueprint_assets")
    html = (assets / "editor.html").read_text(encoding="utf-8")
    css = (assets / "editor.css").read_text(encoding="utf-8")
    script = _bind_model_choices((assets / "editor.js").read_text(encoding="utf-8"))
    return (page.replace("<!-- BLUEPRINT_CONTENT -->", html)
            .replace("</head>", "<style>\n" + css + "\n</style>\n</head>")
            .replace("</body>", "<script>\n" + script + "\n</script>\n</body>"))
