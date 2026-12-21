"""Хранилище учебного реестра."""
import csv
import sqlite3

STATES = ('Обучается', 'Академический отпуск', 'Выпущен', 'Отчислен')
HEAD = ('Билет', 'ФИО', 'Группа', 'Статус')


def connect(path):
    db = sqlite3.connect(path)
    db.execute("""CREATE TABLE IF NOT EXISTS students(
        id INTEGER PRIMARY KEY, ticket TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL, cohort TEXT NOT NULL, state TEXT NOT NULL)""")
    return db


def save(db, ticket, name, cohort, state, key=None):
    data = ticket.strip().upper(), ' '.join(name.split()), cohort.strip().upper(), state
    if not all(data) or state not in STATES:
        raise ValueError('Заполните все поля и выберите статус.')
    if any(v.startswith(('=', '+', '-', '@')) for v in data):
        raise ValueError('Начните поле с буквы или цифры.')
    try:
        with db:
            if key is None:
                return db.execute('INSERT INTO students VALUES(NULL,?,?,?,?)', data).lastrowid
            db.execute('UPDATE students SET ticket=?, name=?, cohort=?, state=? WHERE id=?',
                       (*data, key))
            return key
    except sqlite3.IntegrityError as exc:
        raise ValueError('Этот номер билета уже зарегистрирован.') from exc


def remove(db, key):
    with db:
        db.execute('DELETE FROM students WHERE id=?', (key,))


def select(db, query='', state=''):
    q = query.strip().casefold()
    rows = db.execute('SELECT * FROM students ORDER BY cohort, name')
    return [r for r in rows if (not state or r[4] == state)
            and any(q in field.casefold() for field in r[1:4])]


def export(path, rows):
    with open(path, 'w', newline='', encoding='utf-8-sig') as file:
        writer = csv.writer(file, delimiter=';')
        writer.writerow(HEAD)
        writer.writerows(row[1:] for row in rows)


def demo(db):
    names = ['Белова Анна Игоревна', 'Ветров Илья Олегович', 'Громова Ирина Петровна',
             'Дронов Антон Львович', 'Ершова Вера Сергеевна', 'Зорин Павел Ильич',
             'Иванова Нина Андреевна', 'Крылов Олег Вадимович', 'Лукина Зоя Игоревна',
             'Морозов Ян Петрович', 'Орлова Полина Олеговна', 'Павлов Лев Романович']
    for i, name in enumerate(names):
        save(db, f'У-{101+i}', name, f'ПИ-{21+i//4}', STATES[[0,0,1,0,0,3,0,0,2,0,1,0][i]])
