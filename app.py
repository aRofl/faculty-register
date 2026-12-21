"""Запуск: python app.py [--demo]."""
import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk, messagebox, filedialog
import registry as reg


class App:
    def __init__(self, root, db, demo=False):
        self.root, self.db = root, db
        root.title('Контингент факультета' + ('   •   Демонстрация' if demo else ''))
        root.geometry('970x575')
        root.minsize(810, 480)
        root.configure(bg='#eef3f8')
        root.option_add('*Font', '{Segoe UI} 11')
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('Treeview', rowheight=30, font=('Segoe UI', 11), borderwidth=0)
        style.configure('Treeview.Heading', background='#d7e5ef', padding=6,
                        font=('Segoe UI', 10, 'bold'))
        style.map('Treeview', background=[('selected', '#126d70')])
        style.configure('TButton', padding=6, font=('Segoe UI', 10))
        style.configure('New.TButton', background='#146e70', foreground='white')
        style.map('New.TButton', background=[('active', '#135354')])
        bar = tk.Frame(root, bg='#153451', padx=20, pady=13)
        bar.pack(fill='x')
        tk.Label(bar, text='Контингент факультета', font=('Segoe UI', 17, 'bold'),
                 fg='white', bg='#153451').pack(side='left')
        self.counter = tk.Label(bar, fg='#bde7e2', bg='#153451')
        self.counter.pack(side='right')
        panel = tk.Frame(root, bg='#eef3f8')
        panel.pack(fill='x', padx=20, pady=13)
        self.query = tk.StringVar()
        tk.Label(panel, text='Поиск', bg='#eef3f8').pack(side='left')
        ttk.Entry(panel, textvariable=self.query, width=21).pack(side='left', padx=9)
        self.status = ttk.Combobox(panel, values=('Все статусы', *reg.STATES),
                                   state='readonly', width=22)
        self.status.current(0)
        self.status.pack(side='left')
        self.status.bind('<<ComboboxSelected>>', self.refresh)
        ttk.Button(panel, text='+ Добавить', style='New.TButton',
                   command=self.form).pack(side='right')
        ttk.Button(panel, text='Экспорт CSV', command=self.export).pack(side='right', padx=8)
        bottom = tk.Frame(root, bg='#eef3f8')
        bottom.pack(side='bottom', fill='x', padx=20, pady=12)
        ttk.Button(bottom, text='Изменить', command=self.edit).pack(side='left')
        ttk.Button(bottom, text='Удалить', command=self.delete).pack(side='left', padx=8)
        hint = 'Демо · изменения до закрытия' if demo else 'Поиск по билету, ФИО или группе'
        tk.Label(bottom, text=hint, bg='#eef3f8', fg='#466079').pack(side='right')
        frame = tk.Frame(root)
        frame.pack(fill='both', expand=True, padx=20)
        self.table = ttk.Treeview(frame, columns=reg.HEAD, show='headings', selectmode='browse')
        for col, width in zip(reg.HEAD, (100, 330, 100, 220)):
            self.table.heading(col, text=col, anchor='w')
            self.table.column(col, width=width)
        scroll = ttk.Scrollbar(frame, command=self.table.yview)
        scroll.pack(side='right', fill='y')
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(fill='both', expand=True)
        self.table.tag_configure('odd', background='#f1f6fa')
        self.table.bind('<Double-1>', self.edit)
        self.query.trace_add('write', self.refresh)
        self.refresh()

    def refresh(self, *_):
        state = self.status.get() if self.status.current() else ''
        self.rows = reg.select(self.db, self.query.get(), state)
        self.table.delete(*self.table.get_children())
        for i, row in enumerate(self.rows):
            self.table.insert('', 'end', iid=str(row[0]), values=row[1:],
                              tags=('odd' if i % 2 else 'even',))
        active = sum(row[4] == reg.STATES[0] for row in self.rows)
        self.counter.config(text=f'В выборке  {len(self.rows)}      Обучаются  {active}')

    def selected(self):
        for row in self.rows:
            if str(row[0]) in self.table.selection():
                return row
        messagebox.showinfo('Реестр', 'Сначала выберите строку.')

    def edit(self, event=None):
        row = self.selected()
        if row:
            self.form(row)

    def form(self, row=None):
        win = tk.Toplevel(self.root)
        win.title('Карточка студента')
        win.transient(self.root)
        win.grab_set()
        fields = []
        for i, label in enumerate(reg.HEAD):
            ttk.Label(win, text=label).grid(row=i, column=0, padx=12, pady=9, sticky='w')
            entry = (ttk.Entry(win, width=36) if i < 3 else
                     ttk.Combobox(win, width=34, values=reg.STATES, state='readonly'))
            entry.grid(row=i, column=1, padx=12, pady=9)
            if i == 3:
                entry.set(row[4] if row else reg.STATES[0])
            elif row:
                entry.insert(0, row[i+1])
            fields.append(entry)

        def submit():
            try:
                reg.save(self.db, *(f.get() for f in fields), key=row[0] if row else None)
            except ValueError as exc:
                messagebox.showerror('Проверьте данные', str(exc), parent=win)
                return
            win.destroy()
            self.refresh()

        ttk.Button(win, text='Сохранить', command=submit).grid(row=4, column=1, pady=12)
        fields[0].focus_set()

    def delete(self):
        row = self.selected()
        if row and messagebox.askyesno('Удаление', f'Удалить карточку {row[1]} · {row[2]}?'):
            reg.remove(self.db, row[0])
            self.refresh()

    def export(self):
        path = filedialog.asksaveasfilename(defaultextension='.csv', filetypes=[('CSV', '*.csv')])
        if path:
            try:
                reg.export(path, self.rows)
            except OSError as exc:
                messagebox.showerror('Ошибка записи', str(exc))


if __name__ == '__main__':
    demo = '--demo' in sys.argv
    db = reg.connect(':memory:' if demo else Path(__file__).with_name('faculty.sqlite'))
    if demo:
        reg.demo(db)
    root = tk.Tk()
    App(root, db, demo)
    root.mainloop()
    db.close()
