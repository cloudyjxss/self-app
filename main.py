import flet as ft

import db


def main(page: ft.Page):
    db.setup()
    page.title = "Self app"
    page.theme = ft.Theme(color_scheme_seed="#5B4B8A")

    title_box = ft.TextField(label="New to-do")
    times_box = ft.TextField(
        label="Times", value="1", width=90,
        keyboard_type=ft.KeyboardType.NUMBER,
    )
    period_box = ft.Dropdown(
        value="day", width=160,
        options=[
            ft.DropdownOption(key="day", text="a day"),
            ft.DropdownOption(key="week", text="a week"),
        ],
    )
    items_list = ft.ListView(expand=True, spacing=8)

    def refresh():
        items_list.controls = [item_card(*row) for row in db.get_items()]
        if not items_list.controls:
            items_list.controls = [ft.Text("Nothing yet. Add your first to-do above.")]
        page.update()

    def add(e):
        title = title_box.value.strip()
        try:
            target = int(times_box.value)
        except ValueError:
            target = 0
        times_box.error = None if target > 0 else "1 or more"
        title_box.error = None if title else "Type a name"
        if title and target > 0:
            db.add_item(title, target, period_box.value)
            title_box.value = ""
        refresh()

    def log(item_id):
        db.log_completion(item_id)
        refresh()

    def undo(item_id, period):
        db.undo_completion(item_id, period)
        refresh()

    def confirm_delete(item_id, title):
        def delete(e):
            db.archive_item(item_id)
            page.pop_dialog()
            refresh()

        page.show_dialog(ft.AlertDialog(
            title=ft.Text(f"Delete “{title}”?"),
            actions=[
                ft.TextButton("Cancel", on_click=lambda e: page.pop_dialog()),
                ft.TextButton("Delete", on_click=delete),
            ],
        ))

    def item_card(item_id, title, target, period, count):
        when = "today" if period == "day" else "this week"
        done = " ✓" if count >= target else ""
        return ft.Card(content=ft.Container(padding=12, content=ft.Row([
            ft.Column([
                ft.Text(title, size=16, weight=ft.FontWeight.BOLD),
                ft.Text(f"{count}/{target} {when}{done}"),
                ft.ProgressBar(value=min(count / target, 1)),
            ], expand=True),
            ft.IconButton(ft.Icons.ADD_CIRCLE, tooltip="Log it",
                          on_click=lambda e: log(item_id)),
            ft.IconButton(ft.Icons.UNDO, tooltip="Undo", disabled=count == 0,
                          on_click=lambda e: undo(item_id, period)),
            ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip="Delete",
                          on_click=lambda e: confirm_delete(item_id, title)),
        ])))

    title_box.on_submit = add
    page.add(ft.SafeArea(expand=True, content=ft.Column([
        ft.Text("Daily to-do", size=28, weight=ft.FontWeight.BOLD),
        title_box,
        ft.Row([times_box, period_box, ft.Button("Add", on_click=add)], wrap=True),
        items_list,
    ], expand=True)))
    refresh()


ft.run(main)
