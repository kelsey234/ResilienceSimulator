from nicegui import ui

ui.label('Hello from NiceGUI!').classes('text-3xl text-blue-400')
ui.button('Click me', on_click=lambda: ui.notify('It works! 🚀'))

ui.run(title='Satellite Sim Test', dark=True)
