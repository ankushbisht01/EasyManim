"""Discovery (easy agent, MCP tools) and the universal diagram noun."""

from easymanim import Scene
from easymanim.cli import _AGENT_BEGIN, _AGENT_END, main
from easymanim.errors import EasyManimError


# -- discovery: easy agent -----------------------------------------------------
def test_agent_installs_and_refreshes_in_place(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    notes = tmp_path / "AGENTS.md"
    notes.write_text("# My project\n\nKeep this paragraph.\n")

    assert main(["agent"]) == 0
    text = notes.read_text()
    assert "Keep this paragraph." in text
    assert _AGENT_BEGIN in text and _AGENT_END in text
    assert "self.morph" in text

    # Re-running replaces the block instead of appending a second card.
    assert main(["agent"]) == 0
    assert notes.read_text().count(_AGENT_BEGIN) == 1


def test_agent_creates_missing_targets(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main(["agent", "CLAUDE.md", "GEMINI.md"]) == 0
    assert (tmp_path / "CLAUDE.md").exists() and (tmp_path / "GEMINI.md").exists()


# -- discovery: MCP tool functions --------------------------------------------
def test_mcp_tools_work_without_the_server(tmp_path):
    from easymanim import mcp_server

    assert "## Rules" in mcp_server.api_card()

    scene_file = tmp_path / "scene.py"
    scene_file.write_text(
        "from easymanim import Scene\n\n\n"
        "class Demo(Scene):\n"
        "    def build(self):\n"
        "        self.write(self.title('hi'))\n"
    )
    result = mcp_server.check_scene(str(scene_file), "Demo")
    assert result["ok"] is True

    plan = mcp_server.plan_scene(str(scene_file), "Demo")
    assert plan and plan[0]["action"] == "write"

    template = mcp_server.scaffold_plugin("element", "orbit")
    assert '@element("orbit")' in template


def test_mcp_serve_degrades_gracefully_without_dependency():
    from easymanim import mcp_server

    try:
        import mcp  # noqa: F401
    except ImportError:
        try:
            mcp_server.serve()
        except EasyManimError as exc:
            assert "easymanim[mcp]" in (exc.hint or "")
        else:  # pragma: no cover
            raise AssertionError("serve() should need the mcp package")


# -- the universal diagram noun ------------------------------------------------
def _build(scene_cls):
    scene = scene_cls.dry_run()
    scene.build()
    return scene


def test_diagram_models_an_unseen_domain_as_data():
    class Pipeline(Scene):
        def build(self):
            d = self.diagram(
                ["ingest", "train", "eval", "deploy"],
                [("ingest", "train"), ("train", "eval", "loss"), ("eval", "deploy")],
            )
            self.show(d, at="center")
            self.highlight(d["train"], mode="box")
            self.ripple(d)

    scene = _build(Pipeline)
    actions = [entry.action for entry in scene.plan]
    assert "ripple" in actions  # children populated, so the wave sweeps nodes


def test_diagram_parts_are_addressable():
    class Web(Scene):
        def build(self):
            self.d = self.diagram(
                {"a": "Service A", "b": "Service B"},
                [("a", "b", "gRPC")],
                layout="row",
            )

    scene = _build(Web)
    diagram = scene.d
    assert diagram["a"].raw is diagram.parts["a"]
    assert "a->b" in diagram.parts and "a->b:label" in diagram.parts


def test_diagram_auto_layout_reads_graph_shape():
    import networkx as nx

    from easymanim.diagram import _chain_order, _resolve_layout

    chain = nx.DiGraph([("a", "b"), ("b", "c")])
    order = _chain_order(chain)
    assert order == ["a", "b", "c"]
    # A pipeline reads left-to-right; stacking it vertically runs off frame.
    assert _resolve_layout("auto", chain, order) == "flow"

    branching = nx.DiGraph([("root", "left"), ("root", "right")])
    assert _chain_order(branching) is None
    assert _resolve_layout("auto", branching, None) == "tree"

    loose = nx.DiGraph()
    loose.add_nodes_from(["a", "b", "c"])
    assert _resolve_layout("auto", loose, None) == "grid"


def test_diagram_rows_never_overlap_and_snake_aligns():
    """The geometry behind the misaligned-arrow bug, checked directly."""
    from easymanim.diagram import _Node, _place_rows

    def node(key, width):
        return _Node(key=key, label=key, text_raw=None, width=width, height=0.8)

    row_one = [node("a", 3.0), node("b", 2.0)]
    row_two = [node("c", 1.5)]
    _place_rows([row_one, row_two], gap=0.5, vgap=0.6, snake=True)

    # No horizontal overlap within a row.
    a, b = row_one
    assert b.x - a.x >= (a.width + b.width) / 2

    # Snaked row is right-aligned, so the wrap node sits under the row's end
    # rather than centred (which is what produced the diagonal arrow).
    span = sum(n.width for n in row_one) + 0.5
    assert row_two[0].x + row_two[0].width / 2 == span / 2
    assert row_two[0].y < a.y  # and below it


def test_diagram_widens_gap_to_fit_edge_labels():
    """Edge captions used to be drawn straight over the boxes they sat between."""

    class Labelled(Scene):
        def build(self):
            self.plain = self.diagram(["a", "b"], [("a", "b")], layout="row")
            self.wordy = self.diagram(
                ["a", "b"], [("a", "b", "a very long relationship label")], layout="row"
            )

    scene = _build(Labelled)
    plain_gap = scene.plain.children[1].metadata["center"][0] - (
        scene.plain.children[0].metadata["center"][0]
    )
    wordy_gap = scene.wordy.children[1].metadata["center"][0] - (
        scene.wordy.children[0].metadata["center"][0]
    )
    assert wordy_gap > plain_gap


def test_spotlight_keeps_a_grouped_child_lit():
    """`spotlight(diagram["node"])` must not dim the group holding the node."""

    class Focused(Scene):
        def build(self):
            d = self.diagram(["a", "b", "c"], [("a", "b"), ("b", "c")])
            self.show(d, at="center")
            self.spotlight(d["b"])

    scene = _build(Focused)
    dims = [entry for entry in scene.plan if entry.action == "dim"]
    # Siblings dim individually; the container (and its spotlit child) do not.
    assert len(dims) == 2


def test_diagram_unknown_layout_suggests():
    class Bad(Scene):
        def build(self):
            self.diagram(["x"], layout="circualr")

    try:
        _build(Bad)
    except EasyManimError as exc:
        assert "circle" in exc.did_you_mean
    else:  # pragma: no cover
        raise AssertionError("bad layout should raise")
