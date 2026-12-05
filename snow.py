import requests
import tkinter as tk
from tkinter import messagebox, ttk
from PIL import Image, ImageTk, ImageDraw
import pygame
import random
import os
import threading
import time
import sys

# Функция для правильного поиска файлов внутри .exe
def get_file_path(filename):
    if hasattr(sys, '_MEIPASS'):
        # Если программа запущена как .exe, ищем во временной папке распаковки
        return os.path.join(sys._MEIPASS, filename)
    # Если запущен обычный скрипт, ищем в текущей папке
    return os.path.join(os.path.abspath("."), filename)

# Ссылка на Cloudflare Worker
WORKER_URL = 'https://snowrevision.war-is-end.workers.dev'

file_ids = {
    'Фикс_текста_диалоги_записки.txt': '1BKbk3ZnQGN0bV1bynJqiYAFlsEUpoBXD',
    'setup.exe': '1am3W9799VgPhCnXHc34FxStzFMiNFUG-',
    'data.bin': '1I_j8-TPO3OC3BQ8Z8QT85aBSyILcDgUx'
}
TRACKS = [
    'Aleks_Dumov_-_YA_kadzhit_(SkySound7.net).mp3',
    'Pesn_o_Dovakine_-_Strela_v_kolene_81523866.mp3',
    'Pesn_o_Dovakine_-_Viselnik_81329951.mp3',
    'Pesni-Bardov-Ragnar-ryzhiy---Skyrim(muzofon.com).mp3',
    'Pesni-Bardov-Skaz-o-quotYazykahquot---Skyrim(muzofon.com).mp3',
    'TES-V-Skyrim-Pesni-bardov-Vek-PritesneniyBrat_ya-Buri(muzofon.com).mp3',
    'Yngvild-Дитя-Ночи-_Acoustic_-_skyrim-_yngvild-_elderscrolls-_дитяночи-_aimusic-_fantasy.mp3',
    'Yngvild-Зов-Луны.mp3',
    'Аргонианская-дева-Skyrim-cover-_Neverlove-Альтушка_.mp3',
    'МАВЕН-ЧЕРНЫЙ-ВЕРЕСК-_SKYRIM-SONG__[cut_164sec].mp3',
    'Так-и-знай-Skyrim-cover-_Нейромонах-Феофан-Так-и-знай_-_skyrim-_yngvild-_tes-_aimusic.mp3',
    'ТВОЙ-СЛАДКИЙ-РУЛЕТ-_SKYRIM-SONG_.mp3',
    'Царица-Skyrim-cover-_ANNA-ASTI-Царица_.mp3',
    'Частушки-Skyrim-cover-_Сектор-Газа-Частушки_.mp3',
    'Я-полюбила-каджита-Skyrim-cover-_Краски-Я-полюбила-бандита_.mp3'
]

# Состояние музыки
_queue = []
_last = None
_stopped = False
_paused = False

BUTTON_COLOR = '#654751'
BUTTON_ACTIVE = '#8a6270'
TEXT_COLOR = '#ffffff'

def refill_queue():
    global _queue, _last
    _queue = TRACKS[:]
    random.shuffle(_queue)
    if _last is not None and len(_queue) > 1 and _queue[0] == _last:
        i = random.randint(1, len(_queue) - 1)
        _queue[0], _queue[i] = _queue[i], _queue[0]

def update_track_label(track_name):
    text = os.path.basename(track_name) if track_name != '—' else 'Музыка остановлена'
    panel_canvas.itemconfig(track_text_id, text=text)

def play_next():
    global _last, _stopped, _paused
    _stopped = False
    _paused = False
    if not _queue:
        refill_queue()
    track = _queue.pop(0)
    _last = track
    try:
        pygame.mixer.music.load(get_file_path(track))
        pygame.mixer.music.play()
        update_track_label(track)
        pause_btn.config(text='⏸ Пауза')
    except Exception as e:
        print(f'Не удалось воспроизвести {track}: {e}')
        play_next()

def watch_music():
    if not _stopped and not _paused and not pygame.mixer.music.get_busy():
        play_next()
    root.after(500, watch_music)

def toggle_pause():
    global _paused
    if _stopped:
        return
    if not _paused:
        pygame.mixer.music.pause()
        _paused = True
        pause_btn.config(text='▶ Продолжить')
    else:
        pygame.mixer.music.unpause()
        _paused = False
        pause_btn.config(text='⏸ Пауза')

def stop_music():
    global _stopped, _paused
    pygame.mixer.music.stop()
    _stopped = True
    _paused = False
    pause_btn.config(text='⏸ Пауза')
    update_track_label('—')

def next_track():
    global _paused
    _paused = False
    pygame.mixer.music.stop()
    play_next()

def on_closing():
    try:
        pygame.mixer.music.stop()
    except Exception:
        pass
    root.destroy()

# Процесс скачивания
def download_with_progress(file_id, output_name, progress_label, progress_var):
    url = f"https://drive.google.com/uc?export=download&id={file_id}"
    try:
        session = requests.Session()
        response = session.get(url, stream=True)

        token = None
        for key, value in response.cookies.items():
            if key.startswith('download_warning'):
                token = value
                break

        if token:
            response = session.get(url, params={'confirm': token}, stream=True)

        response.raise_for_status()

        total_size = int(response.headers.get('content-length', 0))
        downloaded = 0
        chunk_size = 8192

        def start_ui():
            panel_canvas.itemconfig(progress_text_id, text=f'Скачивание: {output_name} — 0%')
            progress_var.set(0)
        root.after(0, start_ui)

        with open(output_name + '.part', 'wb') as f:
            for chunk in response.iter_content(chunk_size=chunk_size):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)

                    if total_size > 0:
                        percent = int(downloaded * 100 / total_size)
                    else:
                        percent = min(99, downloaded // 1024 // 100)

                    def update_ui(p=percent, d=downloaded, t=total_size):
                        if t > 0:
                            mb_done = d / (1024 * 1024)
                            mb_total = t / (1024 * 1024)
                            panel_canvas.itemconfig(
                                progress_text_id,
                                text=f'Скачивание: {output_name} — {p}% '
                                     f'({mb_done:.1f} / {mb_total:.1f} МБ)'
                            )
                        else:
                            panel_canvas.itemconfig(
                                progress_text_id,
                                text=f'Скачивание: {output_name} — {p}%'
                            )
                        progress_var.set(p)
                    root.after(0, update_ui)

        os.replace(output_name + '.part', output_name)

        def done_ui():
            panel_canvas.itemconfig(progress_text_id, text=f'Готово: {output_name}')
            progress_var.set(100)
        root.after(0, done_ui)

        time.sleep(1.5)

        def clear_ui():
            panel_canvas.itemconfig(progress_text_id, text='')
            progress_var.set(0)
        root.after(0, clear_ui)

    except Exception as e:
        def err_ui():
            panel_canvas.itemconfig(progress_text_id, text=f'Ошибка скачивания: {e}')
        root.after(0, err_ui)
        print(f'Ошибка при скачивании {output_name}: {e}')

# Проверка наличия файлов
def download_all():
    for name, file_id in file_ids.items():
        if not os.path.exists(name):
            print(f'Файл {name} не найден. Загрузка началась...')
            download_with_progress(file_id, name, None, progress_var)
        else:
            print(f'Файл {name} уже существует')

# Проверка погоды
def get_weather():
    city = city_entry.get().strip()
    if not city:
        messagebox.showwarning('Ошибка', 'Пожалуйста, введите название города.')
        return

    params = {
        'city': city
    }

    try:
        response = requests.get(WORKER_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        temp = data['main']['temp']
        feels_like = data['main']['feels_like']
        humidity = data['main']['humidity']
        description = data['weather'][0]['description'].capitalize()
        city_name = data['name']

        if temp <= 0 and 'снег' in description.lower():
            threading.Thread(target=download_all, daemon=True).start()

        result_text = (
            f'Город: {city_name}\n'
            f'Температура: {temp:.1f}°C\n'
            f'Ощущается как: {feels_like:.1f}°C\n'
            f'Влажность: {humidity}%\n'
            f'Погода: {description}'
        )
        panel_canvas.itemconfig(result_text_id, text=result_text, fill=TEXT_COLOR)

    except requests.exceptions.HTTPError as err:
        if response.status_code == 404:
            msg = 'Город не найден.\nПроверьте название.'
        elif response.status_code == 401:
            msg = 'Ошибка API ключа.\nПроверьте ключ или подождите.'
        elif response.status_code == 400:
            msg = 'Ошибка в запросе.\nПроверьте название города.'
        else:
            msg = f'Ошибка запроса: {err}'
        panel_canvas.itemconfig(result_text_id, text=msg, fill='#ffb3b3')
    except requests.exceptions.ConnectionError:
        panel_canvas.itemconfig(result_text_id,
                                text='Ошибка соединения.\nПроверьте интернет.',
                                fill='#ffb3b3')
    except Exception as e:
        panel_canvas.itemconfig(result_text_id,
                                text=f'Произошла ошибка: {e}',
                                fill='#ffb3b3')

# Интерфейс
root = tk.Tk()
root.title('Проверка на зимнюю ностальгию')
root.geometry('720x720')
root.resizable(False, False)

# Музыка
pygame.mixer.init()
pygame.mixer.music.set_volume(0.5)

# Фон-картинка
image = Image.open(get_file_path('фон.jpg')).resize((720, 720)).convert('RGBA')

# Слой для полупрозрачной плашки
overlay = Image.new('RGBA', (720, 720), (0, 0, 0, 0))
draw = ImageDraw.Draw(overlay)

# Прямоугольник до самого низа
draw.rectangle([0, 460, 720, 720], fill=(101, 71, 81, 180))

# Наложение плашки на фон
image_with_overlay = Image.alpha_composite(image, overlay)

bg = ImageTk.PhotoImage(image_with_overlay)
bg_label = tk.Label(root, image=bg, bd=0)
bg_label.place(x=0, y=0, relwidth=1, relheight=1)

panel_canvas = tk.Canvas(
    root, width=720, height=720,
    bg='#000000',
    highlightthickness=0, bd=0
)
panel_canvas.place(x=0, y=0, relwidth=1, relheight=1)

panel_canvas.create_image(0, 0, image=bg, anchor='nw')

# Заголовок
panel_canvas.create_text(
    360, 40,
    text='За окном Скайрим?',
    font=('Monotype Corsiva', 24, 'italic'),
    fill='white',
    anchor='n'
)

# Панель музыки
track_text_id = panel_canvas.create_text(
    360, 470,
    text='—',
    font=('Monotype Corsiva', 11, 'italic'),
    fill='white',
    anchor='n',
    width=680
)

# Кнопки музыки
pause_btn = tk.Button(
    panel_canvas, text='⏸ Пауза', width=12,
    command=toggle_pause,
    font=('Monotype Corsiva', 11),
    bg=BUTTON_COLOR, fg='white', activebackground=BUTTON_ACTIVE,
    activeforeground='white', relief='flat', bd=0, cursor='hand2'
)
panel_canvas.create_window(210, 505, window=pause_btn, anchor='nw')

stop_btn = tk.Button(
    panel_canvas, text='⏹ Стоп', width=10,
    command=stop_music,
    font=('Monotype Corsiva', 11),
    bg=BUTTON_COLOR, fg='white', activebackground=BUTTON_ACTIVE,
    activeforeground='white', relief='flat', bd=0, cursor='hand2'
)
panel_canvas.create_window(330, 505, window=stop_btn, anchor='nw')

next_btn = tk.Button(
    panel_canvas, text='⏭ Следующий', width=14,
    command=next_track,
    font=('Monotype Corsiva', 11),
    bg=BUTTON_COLOR, fg='white', activebackground=BUTTON_ACTIVE,
    activeforeground='white', relief='flat', bd=0, cursor='hand2'
)
panel_canvas.create_window(430, 505, window=next_btn, anchor='nw')

# Прогресс скачивания
progress_text_id = panel_canvas.create_text(
    360, 545,
    text='',
    font=('Monotype Corsiva', 11, 'italic'),
    fill='white',
    anchor='n'
)

progress_var = tk.DoubleVar()
progress_bar = ttk.Progressbar(
    panel_canvas, variable=progress_var, maximum=100,
    length=420, mode='determinate',
    style='Winter.Horizontal.TProgressbar'
)
panel_canvas.create_window(150, 570, window=progress_bar, anchor='nw')

# Блок погоды
city_entry = tk.Entry(
    panel_canvas,
    font=('Monotype Corsiva', 13),
    width=18, bd=0, relief='flat',
    bg='white', fg='black', insertbackground='black'
)
city_entry.place(x=220, y=590)
city_entry.bind('<Return>', lambda event: get_weather())

btn = tk.Button(
    panel_canvas, text='Узнать погоду',
    command=get_weather,
    font=('Monotype Corsiva', 13),
    bg=BUTTON_COLOR, fg='white',
    activebackground=BUTTON_ACTIVE, activeforeground='white',
    relief='flat', bd=0, cursor='hand2',
    padx=12, pady=3
)
btn.place(x=380, y=585)

# Результат погоды
result_text_id = panel_canvas.create_text(
    360, 625,
    text='Введи свой город и нажми кнопку',
    font=('Monotype Corsiva', 11),
    fill='white',
    anchor='n',
    justify='center',
    width=680
)

style = ttk.Style()
style.theme_use('clam')
style.configure(
    'Winter.Horizontal.TProgressbar',
    troughcolor='#2b2b33',
    background='#654751',
    bordercolor='#2b2b33',
    lightcolor='#654751',
    darkcolor='#654751',
    thickness=14
)

# Вызов функций
refill_queue()
play_next()
watch_music()

root.protocol('WM_DELETE_WINDOW', on_closing)
root.mainloop()