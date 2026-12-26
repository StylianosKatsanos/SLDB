import sys

from PySide6.QtWidgets import QApplication

from sld.controller import SLDController
from sld.graph_view import NodeItem
from sld.model import RelationshipRow, SLDModel
from sld.view import SLDView


def get_app():
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)
    return app


def make_controller(tmp_path):
    get_app()
    model = SLDModel(tmp_path / "graph.db", "Project")
    model.ensure_schema()
    root = model.root_node_id()
    hv = model.add_relationship(RelationshipRow("HV", "", "HV", parent_id=root))
    for name in ("Inv_B", "Inv_A"):
        model.add_relationship(RelationshipRow(name, "", "Inverter", parent_id=hv))
    view = SLDView()
    return SLDController(model, view), view, hv


def node_names(view):
    return sorted(
        (item.node_id, item.childItems()[1].text())
        for item in view.graph.canvas.scene().items()
        if isinstance(item, NodeItem)
    )


def test_graph_shows_parent_and_children_of_selected_node(tmp_path):
    controller, view, hv = make_controller(tmp_path)
    view.select_node(hv)

    assert view.graph.incoming_label.text() == "Incoming  <b>1</b>"
    assert view.graph.outgoing_label.text() == "Outgoing  <b>2</b>"
    assert [name for _, name in node_names(view)] == ["Project", "HV", "Inv_B", "Inv_A"]


def test_root_has_no_incoming(tmp_path):
    controller, view, hv = make_controller(tmp_path)
    view.select_node(controller.model.root_node_id())

    assert view.graph.incoming_label.text() == "Incoming  <b>0</b>"
    assert view.graph.outgoing_label.text() == "Outgoing  <b>1</b>"


def test_clicking_a_graph_node_selects_it_in_the_tree(tmp_path):
    controller, view, hv = make_controller(tmp_path)
    view.select_node(hv)
    child_id = controller.model.get_node_id("Inv_A")

    view.graph.node_clicked.emit(child_id)

    assert view.selected_node_id() == child_id
    assert view.graph.incoming_label.text() == "Incoming  <b>1</b>"
    assert view.graph.outgoing_label.text() == "Outgoing  <b>0</b>"
