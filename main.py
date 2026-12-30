import json
import os
from datetime import datetime

from kivy.app import App
from kivy.core.text import LabelBase
from kivy.graphics import Color, Line, Ellipse
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget


FONT_NAME = "Roboto"
FONT_PATH = os.path.join("assets", "MyanmarFont.ttf")
if os.path.exists(FONT_PATH):
    LabelBase.register(name="MyanmarFont", fn_regular=FONT_PATH)
    FONT_NAME = "MyanmarFont"


class PatternPad(Widget):
    """3x3 Android pattern lock widget with undo and clear support."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.sequence = []
        self.dots = []
        self.current_pos = None
        self.bind(pos=self._update_dots, size=self._update_dots)

    def _update_dots(self, *args):
        w, h = self.width, self.height
        if w <= 0 or h <= 0:
            return
        pad_x = w * 0.16
        pad_y = h * 0.14
        step_x = (w - 2 * pad_x) / 2.0
        step_y = (h - 2 * pad_y) / 2.0
        self.dots = []
        for row in range(3):
            for col in range(3):
                idx = row * 3 + col + 1
                cx = self.x + pad_x + col * step_x
                cy = self.y + self.height - pad_y - row * step_y
                self.dots.append((idx, cx, cy))
        self.redraw()

    def _hit_dot(self, x, y):
        hit_r = min(self.width, self.height) * 0.11
        for idx, cx, cy in self.dots:
            if ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 <= hit_r:
                return idx
        return None

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        touch.grab(self)
        self.current_pos = touch.pos
        hit = self._hit_dot(*touch.pos)
        if hit and hit not in self.sequence:
            self.sequence.append(hit)
        self.redraw()
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return super().on_touch_move(touch)
        self.current_pos = touch.pos
        hit = self._hit_dot(*touch.pos)
        if hit and hit not in self.sequence:
            self.sequence.append(hit)
        self.redraw()
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return super().on_touch_up(touch)
        touch.ungrab(self)
        self.current_pos = None
        self.redraw()
        return True

    def undo(self):
        if self.sequence:
            self.sequence.pop()
            self.redraw()

    def clear(self):
        self.sequence = []
        self.current_pos = None
        self.redraw()

    def get_pattern_text(self):
        return " -> ".join(str(n) for n in self.sequence) if self.sequence else "None"

    def redraw(self):
        self.canvas.clear()
        with self.canvas:
            Color(0.14, 0.16, 0.22, 1)
            Line(rectangle=(self.x, self.y, self.width, self.height), width=1.2)

            dot_map = {idx: (cx, cy) for idx, cx, cy in self.dots}
            Color(0.25, 0.72, 0.95, 1)
            if len(self.sequence) >= 2:
                pts = []
                for idx in self.sequence:
                    if idx in dot_map:
                        pts.extend(dot_map[idx])
                if len(pts) >= 4:
                    Line(points=pts, width=3)

            if self.sequence and self.current_pos:
                last_idx = self.sequence[-1]
                if last_idx in dot_map:
                    lx, ly = dot_map[last_idx]
                    Line(points=[lx, ly, self.current_pos[0], self.current_pos[1]], width=2)

            r = max(dp(8), min(self.width, self.height) * 0.045)
            for idx, cx, cy in self.dots:
                if idx in self.sequence:
                    Color(0.25, 0.85, 0.55, 1)
                else:
                    Color(0.75, 0.78, 0.85, 1)
                Ellipse(pos=(cx - r, cy - r), size=(r * 2, r * 2))


class VoucherApp(App):
    def build(self):
        self.title = "Kyine Dee Mobile Voucher"
        self.data_file = os.path.join(self.user_data_dir, "vouchers.json")
        os.makedirs(self.user_data_dir, exist_ok=True)

        root = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))

        header = Label(
            text="KYINE DEE MOBILE - REPAIR RECEIPT",
            font_name=FONT_NAME,
            font_size=dp(18),
            size_hint_y=None,
            height=dp(36),
        )
        root.add_widget(header)

        scroll = ScrollView()
        form = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
        form.bind(minimum_height=form.setter("height"))

        self.date_input = TextInput(
            text=datetime.now().strftime("%Y-%m-%d %H:%M"),
            hint_text="Date / Time",
            font_name=FONT_NAME,
            multiline=False,
            size_hint_y=None,
            height=dp(42),
        )
        self.customer_input = TextInput(
            hint_text="Customer Name / Phone",
            font_name=FONT_NAME,
            multiline=False,
            size_hint_y=None,
            height=dp(42),
        )
        self.device_input = TextInput(
            hint_text="Device Model / IMEI",
            font_name=FONT_NAME,
            multiline=False,
            size_hint_y=None,
            height=dp(42),
        )
        self.pin_input = TextInput(
            hint_text="Screen PIN / Password",
            font_name=FONT_NAME,
            multiline=False,
            size_hint_y=None,
            height=dp(42),
        )
        self.error_input = TextInput(
            hint_text="Error / Repair Notes",
            font_name=FONT_NAME,
            multiline=True,
            size_hint_y=None,
            height=dp(84),
        )

        for w in (
            self.date_input,
            self.customer_input,
            self.device_input,
            self.pin_input,
            self.error_input,
        ):
            form.add_widget(w)

        form.add_widget(
            Label(
                text="Pattern Lock (3x3)",
                font_name=FONT_NAME,
                size_hint_y=None,
                height=dp(26),
                halign="left",
            )
        )

        self.pattern_pad = PatternPad(size_hint_y=None, height=dp(210))
        form.add_widget(self.pattern_pad)

        p_btns = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(40))
        undo_btn = Button(text="Undo Dot", font_name=FONT_NAME)
        undo_btn.bind(on_press=lambda *_: self.pattern_pad.undo())
        clear_btn = Button(text="Clear Pattern", font_name=FONT_NAME)
        clear_btn.bind(on_press=lambda *_: self.pattern_pad.clear())
        p_btns.add_widget(undo_btn)
        p_btns.add_widget(clear_btn)
        form.add_widget(p_btns)

        actions = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(46))
        save_btn = Button(text="Save Voucher", font_name=FONT_NAME)
        save_btn.bind(on_press=self.save_voucher)
        view_btn = Button(text="Saved List", font_name=FONT_NAME)
        view_btn.bind(on_press=self.show_saved)
        actions.add_widget(save_btn)
        actions.add_widget(view_btn)
        form.add_widget(actions)

        scroll.add_widget(form)
        root.add_widget(scroll)
        return root

    def _load_records(self):
        if not os.path.exists(self.data_file):
            return []
        try:
            with open(self.data_file, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def save_voucher(self, *_):
        record = {
            "datetime": self.date_input.text.strip(),
            "customer": self.customer_input.text.strip(),
            "device": self.device_input.text.strip(),
            "pin": self.pin_input.text.strip(),
            "pattern": self.pattern_pad.get_pattern_text(),
            "error": self.error_input.text.strip(),
        }
        records = self._load_records()
        records.append(record)
        with open(self.data_file, "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=2)

        self.customer_input.text = ""
        self.device_input.text = ""
        self.pin_input.text = ""
        self.error_input.text = ""
        self.pattern_pad.clear()
        self.date_input.text = datetime.now().strftime("%Y-%m-%d %H:%M")

        Popup(
            title="Saved",
            content=Label(text="Voucher saved to JSON.", font_name=FONT_NAME),
            size_hint=(0.75, 0.3),
        ).open()

    def show_saved(self, *_):
        records = self._load_records()
        if not records:
            text = "No saved vouchers yet."
        else:
            lines = []
            for i, r in enumerate(reversed(records[-20:]), 1):
                lines.append(
                    f"{i}. [{r.get('datetime','')}] {r.get('customer','')} - {r.get('device','')}\n"
                    f"   PIN: {r.get('pin','')} | Pattern: {r.get('pattern','')}\n"
                    f"   Note: {r.get('error','')}"
                )
            text = "\n\n".join(lines)

        content = ScrollView()
        lbl = Label(
            text=text,
            font_name=FONT_NAME,
            size_hint_y=None,
            text_size=(dp(300), None),
        )
        lbl.bind(texture_size=lbl.setter("size"))
        content.add_widget(lbl)
        Popup(title="Recent Vouchers", content=content, size_hint=(0.92, 0.8)).open()


if __name__ == "__main__":
    VoucherApp().run()
