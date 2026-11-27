"""Віконна картотека. Мережа працює поза потоком Tk."""
import argparse
from pathlib import Path
from queue import Empty, Queue
import threading
import tkinter as tk
from tkinter import ttk

from portrait_cache import PortraitCache
from remote_catalog import GenshinSource, demo_cards

PALETTE = [('#8da5c6', '#385c86'), ('#b6a382', '#695143'),
           ('#8abdb5', '#355c57'), ('#cd9e9a', '#854a50')]


def draw_demo(canvas, index):
    """Оригінальна умовна ілюстрація, без сторонніх ресурсів."""
    background, fill = PALETTE[index % len(PALETTE)]
    canvas.create_rectangle(0, 0, 110, 110, fill=background, outline='')
    canvas.create_oval(25, 9, 85, 74, fill=fill, outline='')
    canvas.create_oval(35, 24, 75, 68, fill='#e2b091', outline='')
    canvas.create_oval(16, 67, 94, 131, fill=fill, outline='')
    canvas.create_oval(43, 44, 47, 48, fill='#332923', outline='')
    canvas.create_oval(63, 44, 67, 48, fill='#332923', outline='')
    canvas.create_arc(46, 45, 64, 59, start=205, extent=130, style=tk.ARC)
    canvas.create_polygon(86, 22, 91, 27, 86, 32, 81, 27, fill='#fff3bd', outline='')


class CatalogWindow:
    def __init__(self, root, cache=None):
        self.root = root
        self.cache = cache or PortraitCache()
        self.events = Queue()
        self.images = []
        self.busy = False
        root.title('Каталог персонажів')
        root.geometry('700x480')
        root.minsize(450, 320)
        header = ttk.Frame(root, padding=12)
        header.pack(fill='x')
        ttk.Label(header, text='Каталог персонажів', font=('TkDefaultFont', 19, 'bold')).pack(side='left')
        self.download = ttk.Button(header, text='Завантажити з API', command=self.load_online)
        self.download.pack(side='right')
        self.status = tk.StringVar()
        ttk.Label(root, textvariable=self.status, padding=(12, 0, 12, 8)).pack(anchor='w')
        body = ttk.Frame(root, padding=(12, 0, 12, 12))
        body.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(body, borderwidth=0, highlightthickness=0)
        bar = ttk.Scrollbar(body, orient='vertical', command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=bar.set)
        bar.pack(side='right', fill='y')
        self.canvas.pack(side='left', expand=True, fill='both')
        self.cards = ttk.Frame(self.canvas)
        self.window = self.canvas.create_window(0, 0, anchor='nw', window=self.cards)
        self.cards.bind('<Configure>', lambda event: self.canvas.configure(
            scrollregion=self.canvas.bbox('all')))
        self.canvas.bind('<Configure>', lambda event: self.canvas.itemconfigure(self.window, width=event.width))
        self.root.bind('<MouseWheel>', self.wheel)
        self.root.bind('<Button-4>', self.wheel)
        self.root.bind('<Button-5>', self.wheel)
        self.show([(card, None) for card in demo_cards()], demo=True)
        self.status.set('Демонстраційні картки • працюють без інтернету')
        self.root.after(80, self.poll)

    def wheel(self, event):
        if getattr(event, 'num', None) in (4, 5):
            step = -1 if event.num == 4 else 1
        else:
            step = -1 if event.delta > 0 else 1
        self.canvas.yview_scroll(step, 'units')

    def show(self, pairs, demo=False):
        for widget in self.cards.winfo_children():
            widget.destroy()
        self.images.clear()
        for index, (card, path) in enumerate(pairs):
            item = ttk.Frame(self.cards, padding=10, relief='ridge')
            item.pack(fill='x', pady=(0, 8))
            picture = tk.Canvas(item, width=110, height=110, highlightthickness=0)
            picture.pack(side='left', padx=(0, 12))
            if demo:
                draw_demo(picture, index)
            elif path:
                try:
                    image = tk.PhotoImage(file=str(path))
                    scale = max(1, (max(image.width(), image.height()) + 109) // 110)
                    image = image.subsample(scale) if scale > 1 else image
                    picture.create_image(55, 55, image=image)
                    self.images.append(image)
                except tk.TclError:
                    picture.create_text(55, 55, text='Немає\nпортрета', justify='center')
            else:
                picture.create_text(55, 55, text='Немає\nпортрета', justify='center')
            info = ttk.Frame(item)
            info.pack(side='left', anchor='n', fill='both', expand=True)
            ttk.Label(info, text=card.name, font=('TkDefaultFont', 14, 'bold')).pack(anchor='w')
            ttk.Label(info, text=card.subtitle).pack(anchor='w', pady=(5, 3))
            description = ttk.Label(info, text=card.description, justify='left', wraplength=390)
            description.pack(fill='x', anchor='w')
            info.bind('<Configure>', lambda e, label=description: label.configure(wraplength=max(110, e.width - 4)))
        self.canvas.yview_moveto(0)

    def load_online(self):
        if self.busy:
            return
        self.busy = True
        self.download.state(['disabled'])
        self.status.set('Завантажую дані й портрети…')
        threading.Thread(target=self.load_background, daemon=True).start()

    def load_background(self):
        try:
            cards, errors = GenshinSource().load()
            pairs = []
            missing = 0
            for card in cards:
                try:
                    pairs.append((card, self.cache.portrait(card)))
                except (OSError, ValueError):
                    pairs.append((card, None))
                    missing += 1
            self.events.put((pairs, f'Genshin API: {len(pairs)} карток; без портрета: {missing}; пропущено: {len(errors)}'))
        except (OSError, ValueError):
            self.events.put((None, 'API недоступний. Попередні картки залишено. Спробуйте пізніше.'))

    def poll(self):
        try:
            pairs, message = self.events.get_nowait()
        except Empty:
            pass
        else:
            if pairs is not None:
                self.show(pairs)
            self.status.set(message)
            self.busy = False
            self.download.state(['!disabled'])
        self.root.after(80, self.poll)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Графічний каталог персонажів')
    parser.add_argument('--smoke-test', action='store_true', help='створити вікно, перевірити картки й закрити')
    parser.add_argument('--cache', type=Path, help='інша папка для портретів')
    args = parser.parse_args(argv)
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        parser.exit(1, f'Не вдалося відкрити графічне вікно: {exc}\n')
    app = CatalogWindow(root, PortraitCache(args.cache))
    if args.smoke_test:
        root.update_idletasks()
        assert len(app.cards.winfo_children()) == len(demo_cards())
        root.destroy()
        print('GUI: демонстраційні картки та вікно створено.')
        return 0
    root.mainloop()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
