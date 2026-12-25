# -*- coding: utf-8 -*-
"""Graph tab: the selected node with its parent (incoming) and children (outgoing).

UI only, like view.py: the controller hands over RelationshipRows and this
widget draws them. Clicking a node emits ``node_clicked`` with its NodeID.
"""
from __future__ import annotations

from typing import List, Optional

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import (
    QGraphicsItem,
    QGraphicsPathItem,
    QGraphicsScene,
    QGraphicsSimpleTextItem,
    QGraphicsView,
    QHBoxLayout,
    QLabel,
    QToolButton,
    QWidget,
)

from .model import RelationshipRow

NODE_WIDTH = 220
NODE_HEIGHT = 72
COLUMN_GAP = 140
ROW_GAP = 22
EDGE_LABEL = "child"

MIN_ZOOM = 0.1
MAX_ZOOM = 3.0
ZOOM_STEP = 1.15

BACKGROUND = QColor("#f8f9fb")
DOT = QColor("#d5d9e0")
CARD = QColor("#ffffff")
CARD_BORDER = QColor("#dde1e7")
SELECTED_CARD = QColor("#fbeee0")
SELECTED_BORDER = QColor("#d9822b")
ICON_BACKGROUND = QColor("#e8eefc")
ICON_TEXT = QColor("#2f5bd3")
TITLE_TEXT = QColor("#1f2328")
SUBTITLE_TEXT = QColor("#57606a")
EDGE = QColor("#9a9a9a")


class NodeItem(QGraphicsPathItem):
    """A rounded card: type initial in a small icon, the name and the type."""

    def __init__(self, rel: RelationshipRow, selected: bool) -> None:
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, NODE_WIDTH, NODE_HEIGHT), 10, 10)
        super().__init__(path)
        self.node_id = rel.node_id
        self.setBrush(QBrush(SELECTED_CARD if selected else CARD))
        self.setPen(QPen(SELECTED_BORDER if selected else CARD_BORDER, 2 if selected else 1))
        if not selected:
            self.setCursor(Qt.PointingHandCursor)
            self.setToolTip(f"Show '{rel.entry_name}'")

        entry_type = rel.entry_type or "—"

        icon_path = QPainterPath()
        icon_path.addRoundedRect(QRectF(0, 0, 36, 36), 8, 8)
        icon = QGraphicsPathItem(icon_path, self)
        icon.setPos(12, (NODE_HEIGHT - 36) / 2)
        icon.setBrush(QBrush(ICON_BACKGROUND))
        icon.setPen(QPen(Qt.NoPen))
        initial = QGraphicsSimpleTextItem(entry_type[:1].upper(), icon)
        initial_font = QFont()
        initial_font.setBold(True)
        initial_font.setPointSize(11)
        initial.setFont(initial_font)
        initial.setBrush(QBrush(ICON_TEXT))
        bounds = initial.boundingRect()
        initial.setPos((36 - bounds.width()) / 2, (36 - bounds.height()) / 2)

        text_left = 60
        text_width = NODE_WIDTH - text_left - 12

        title = QGraphicsSimpleTextItem(self)
        title_font = QFont()
        title_font.setBold(True)
        title_font.setPointSize(10)
        title.setFont(title_font)
        title.setBrush(QBrush(TITLE_TEXT))
        title.setText(_elide(title, rel.entry_name, text_width))
        title.setPos(text_left, 16)

        subtitle = QGraphicsSimpleTextItem(self)
        subtitle_font = QFont("Monospace")
        subtitle_font.setStyleHint(QFont.Monospace)
        subtitle_font.setPointSize(9)
        subtitle.setFont(subtitle_font)
        subtitle.setBrush(QBrush(SUBTITLE_TEXT))
        subtitle.setText(_elide(subtitle, entry_type, text_width))
        subtitle.setPos(text_left, 40)

    def left_anchor(self) -> QPointF:
        return self.pos() + QPointF(0, NODE_HEIGHT / 2)

    def right_anchor(self) -> QPointF:
        return self.pos() + QPointF(NODE_WIDTH, NODE_HEIGHT / 2)


def _elide(item: QGraphicsSimpleTextItem, text: str, width: float) -> str:
    return QFontMetricsF(item.font()).elidedText(text, Qt.ElideRight, width)


class GraphCanvas(QGraphicsView):
    """Dotted, zoomable, pannable canvas. Emits the NodeID of a clicked card."""

    node_clicked = Signal(int)
    zoom_changed = Signal(float)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setScene(QGraphicsScene(self))
        self.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setFrameShape(QGraphicsView.NoFrame)

    def zoom(self) -> float:
        return self.transform().m11()

    def set_zoom(self, factor: float) -> None:
        factor = max(MIN_ZOOM, min(MAX_ZOOM, factor))
        self.scale(factor / self.zoom(), factor / self.zoom())
        self.zoom_changed.emit(self.zoom())

    def fit(self) -> None:
        rect = self.scene().itemsBoundingRect()
        if rect.isEmpty():
            return
        self.resetTransform()
        self.fitInView(rect.adjusted(-40, -40, 40, 40), Qt.KeepAspectRatio)
        # Never blow a small graph up past its natural size.
        if self.zoom() > 1.0:
            self.resetTransform()
            self.centerOn(rect.center())
        self.zoom_changed.emit(self.zoom())

    def wheelEvent(self, event) -> None:
        step = ZOOM_STEP if event.angleDelta().y() > 0 else 1 / ZOOM_STEP
        self.set_zoom(self.zoom() * step)

    def mousePressEvent(self, event) -> None:
        item = self.itemAt(event.position().toPoint())
        while item is not None and not isinstance(item, NodeItem):
            item = item.parentItem()
        if event.button() == Qt.LeftButton and isinstance(item, NodeItem) and item.node_id is not None:
            self.node_clicked.emit(item.node_id)
            return
        super().mousePressEvent(event)

    def drawBackground(self, painter: QPainter, rect: QRectF) -> None:
        painter.fillRect(rect, BACKGROUND)
        spacing = 20
        painter.setPen(QPen(DOT, 2))
        left = int(rect.left()) - int(rect.left()) % spacing
        top = int(rect.top()) - int(rect.top()) % spacing
        points = [
            QPointF(x, y)
            for x in range(left, int(rect.right()) + 1, spacing)
            for y in range(top, int(rect.bottom()) + 1, spacing)
        ]
        painter.drawPoints(points)


class NodeGraphView(QWidget):
    """The Graph tab: canvas, Incoming/Outgoing counters and zoom controls."""

    node_clicked = Signal(int)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.canvas = GraphCanvas(self)
        self.canvas.node_clicked.connect(self.node_clicked.emit)
        self.canvas.zoom_changed.connect(self._update_zoom_label)

        self.incoming_label = self._badge()
        self.outgoing_label = self._badge()

        self.zoom_bar = QWidget(self)
        self.zoom_bar.setObjectName("zoomBar")
        self.zoom_bar.setStyleSheet(
            "#zoomBar { background: white; border: 1px solid #dde1e7; border-radius: 8px; }"
            "QToolButton { border: none; padding: 4px 8px; font-size: 14px; }"
            "QToolButton:hover { background: #eef1f5; border-radius: 4px; }"
        )
        bar_layout = QHBoxLayout(self.zoom_bar)
        bar_layout.setContentsMargins(6, 4, 6, 4)
        self.zoom_out_button = self._tool_button("−", "Zoom out", lambda: self.canvas.set_zoom(self.canvas.zoom() / ZOOM_STEP))
        self.zoom_label = QLabel("100%")
        self.zoom_label.setAlignment(Qt.AlignCenter)
        self.zoom_label.setMinimumWidth(48)
        self.zoom_in_button = self._tool_button("+", "Zoom in", lambda: self.canvas.set_zoom(self.canvas.zoom() * ZOOM_STEP))
        self.fit_button = self._tool_button("⛶", "Fit to view", self.canvas.fit)
        for widget in (self.zoom_out_button, self.zoom_label, self.zoom_in_button, self.fit_button):
            bar_layout.addWidget(widget)

        self.set_graph(None, None, [])

    def _badge(self) -> QLabel:
        label = QLabel(self)
        label.setStyleSheet(
            "background: white; border: 1px solid #dde1e7; border-radius: 8px;"
            "padding: 4px 10px; color: #57606a;"
        )
        return label

    def _tool_button(self, text: str, tooltip: str, slot) -> QToolButton:
        button = QToolButton(self.zoom_bar)
        button.setText(text)
        button.setToolTip(tooltip)
        button.clicked.connect(slot)
        return button

    def _update_zoom_label(self, zoom: float) -> None:
        self.zoom_label.setText(f"{round(zoom * 100)}%")

    def set_graph(
        self,
        rel: Optional[RelationshipRow],
        parent: Optional[RelationshipRow],
        children: List[RelationshipRow],
    ) -> None:
        """Draw ``rel`` in the middle, ``parent`` on the left and ``children`` on the right."""
        scene = self.canvas.scene()
        scene.clear()
        incoming = 1 if rel is not None and parent is not None else 0
        outgoing = len(children) if rel is not None else 0
        self.incoming_label.setText(f"Incoming  <b>{incoming}</b>")
        self.outgoing_label.setText(f"Outgoing  <b>{outgoing}</b>")
        self._place_overlays()
        if rel is None:
            return

        center = self._add_node(rel, selected=True, x=0, y=0)
        column_x = NODE_WIDTH + COLUMN_GAP
        if parent is not None:
            parent_item = self._add_node(parent, selected=False, x=-column_x, y=0)
            self._add_edge(parent_item.right_anchor(), center.left_anchor())

        total_height = len(children) * NODE_HEIGHT + max(len(children) - 1, 0) * ROW_GAP
        top = (NODE_HEIGHT - total_height) / 2
        for index, child in enumerate(children):
            child_item = self._add_node(child, selected=False, x=column_x, y=top + index * (NODE_HEIGHT + ROW_GAP))
            self._add_edge(center.right_anchor(), child_item.left_anchor())

        scene.setSceneRect(scene.itemsBoundingRect().adjusted(-2000, -2000, 2000, 2000))
        self.canvas.fit()

    def _add_node(self, rel: RelationshipRow, *, selected: bool, x: float, y: float) -> NodeItem:
        item = NodeItem(rel, selected)
        item.setPos(x, y)
        item.setZValue(1)
        self.canvas.scene().addItem(item)
        return item

    def _add_edge(self, start: QPointF, end: QPointF) -> None:
        scene = self.canvas.scene()
        bend = (end.x() - start.x()) / 2
        path = QPainterPath(start)
        path.cubicTo(start + QPointF(bend, 0), end - QPointF(bend, 0), end)
        edge = scene.addPath(path, QPen(EDGE, 1.5))
        edge.setFlag(QGraphicsItem.ItemIsSelectable, False)

        arrow = QPolygonF([end, end + QPointF(-9, -5), end + QPointF(-9, 5)])
        scene.addPolygon(arrow, QPen(EDGE, 1), QBrush(EDGE))

        label = scene.addSimpleText(EDGE_LABEL)
        label_font = QFont("Monospace")
        label_font.setStyleHint(QFont.Monospace)
        label_font.setPointSize(8)
        label.setFont(label_font)
        label.setBrush(QBrush(SUBTITLE_TEXT))
        anchor = path.pointAtPercent(0.55)
        label.setPos(anchor.x() - label.boundingRect().width() / 2, anchor.y() - label.boundingRect().height() - 4)
        label.setZValue(2)

    def _place_overlays(self) -> None:
        margin = 12
        for label in (self.incoming_label, self.outgoing_label):
            label.adjustSize()
        self.incoming_label.move(margin, margin)
        self.outgoing_label.move(self.width() - self.outgoing_label.width() - margin, margin)
        self.zoom_bar.adjustSize()
        self.zoom_bar.move(
            (self.width() - self.zoom_bar.width()) // 2,
            self.height() - self.zoom_bar.height() - margin,
        )
        for widget in (self.incoming_label, self.outgoing_label, self.zoom_bar):
            widget.raise_()

    def resizeEvent(self, event) -> None:
        self.canvas.setGeometry(self.rect())
        self._place_overlays()
        super().resizeEvent(event)

    def showEvent(self, event) -> None:
        # The graph may have been drawn while the tab was hidden (zero size).
        super().showEvent(event)
        self.canvas.setGeometry(self.rect())
        self._place_overlays()
        self.canvas.fit()
