import sys

from PySide6.QtWidgets import QApplication

from sld.dialogs import AddNodeDialog, EditNodeDialog
from sld.model import RelationshipRow


def get_app():
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)
    return app


def test_add_dialog_has_multiple_inputs():
    get_app()
    dialog = AddNodeDialog(title="Add node", data=RelationshipRow("", "Parent", None))

    assert hasattr(dialog, "multiple_checkbox")
    assert not dialog.number_spin.isEnabled()
    assert set(dialog.get_payload()) == {
        "entry_name", "attached_to", "entry_type", "is_multiple", "multiple_count",
    }


def test_edit_dialog_has_no_multiple_inputs():
    get_app()
    dialog = EditNodeDialog(title="Edit node", data=RelationshipRow("Inv_1", "Parent", "Inverter"))

    assert not hasattr(dialog, "multiple_checkbox")
    assert dialog.get_payload() == {
        "entry_name": "Inv_1", "attached_to": "Parent", "entry_type": "Inverter",
    }
