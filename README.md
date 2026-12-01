# Теми Pavver для KDE 6

Монорепозиторій візуальної родини Pavver для KDE Plasma 6.
SDDM і KScreenLocker використовують одну QML-реалізацію на основі можливостей платформи, а їхні окремі каталоги містять лише адаптери API, точки входу, метадані, інсталятори та прев'ю.

<p align="center">
  <img src="sddm/preview.png" alt="Тема Pavver для KDE Plasma 6" width="85%" />
</p>

## Історія проєкту

Цей репозиторій є продовженням [pavver-sddm-theme](https://github.com/pavver/pavver-sddm-theme) і [pavver-plasma-lockscreen](https://github.com/pavver/pavver-plasma-lockscreen).
Раніше окремі проєкти було об'єднано в один монорепозиторій, щоб розробляти спільний візуальний інтерфейс в одному місці, синхронно випускати релізи та встановлювати всі компоненти через єдиний процес пакування.

## Структура

```text
pavver-kde6-themes/
├── shared/PavverTheme/       # Єдине джерело спільного візуального QML
│   ├── Theme.qml             # Кольори, типографіка, геометрія та анімації
│   ├── AuthCard.qml          # Картка автентифікації на основі можливостей
│   ├── AnimatedBackground.qml
│   ├── Clock.qml
│   ├── LoginLoader.qml
│   ├── VirtualKeyboard.qml
│   ├── assets/
│   └── fonts/
├── sddm/                     # Тема й адаптер SDDM для Qt 6
├── lockscreen/               # Тема й адаптер KScreenLocker для Plasma 6
├── wallpaper/                # Нативний плагін Plasma/Wallpaper
├── splash/                   # Заставка запуску Plasma
└── plymouth/                 # Екран завантаження й вимкнення
```

Елементи `PavverTheme` усередині цільових каталогів є відносними симлінками для розробки.
Інсталятори розгортають їх у звичайні каталоги, тому кожен встановлений компонент є автономним пакетом і не залежить від дерева вихідного коду.

## Оформлення

Редагуйте [`shared/PavverTheme/Theme.qml`](shared/PavverTheme/Theme.qml), щоб налаштувати всю візуальну родину.
Наприклад, зміна `clockText` змінює колір годинника в кожному компоненті:

```qml
property color clockText: "#ff3030"
```

У цьому самому файлі визначено фірмові кольори, кольори тексту й поверхонь, стани дій, джерело шрифту, радіуси, розміри кнопок і тривалість анімацій.

## Контракт можливостей

`AuthCard.qml` не звертається безпосередньо до SDDM або KScreenLocker.
Цільові компоненти передають йому необов'язкові моделі та можливості:

- модель користувачів вмикає вибір користувача;
- `allowManualUsername` дозволяє вводити ім'я користувача вручну;
- модель сеансів вмикає вибір сеансу;
- `passwordlessMode` замінює введення пароля підтвердженням;
- прапорці системних можливостей визначають видимість кнопок живлення;
- розкладку клавіатури та стан Caps Lock надає адаптер цільової платформи.

Системні операції передаються через сигнали QML.
Лише `SddmBackend.qml` і `LockScreenBackend.qml` звертаються до API відповідних платформ.

## Тести для розробки

```bash
qml6 shared/demo/Preview.qml
qml6 shared/demo/Preview.qml -- --compact
```

```bash
cd sddm
qml6 demo/Preview.qml
sddm-greeter-qt6 --test-mode --theme .
```

```bash
cd lockscreen
qml6 demo/Preview.qml
qml6 demo/PasswordlessPreview.qml
```

Перед встановленням зберіть і перевірте всі автономні компоненти:

```bash
./scripts/build.sh
./tests/test-packaging.sh
```

## Встановлення

Пакети дистрибутива є рекомендованим способом встановлення, оскільки пакетний менеджер керує оновленням і видаленням файлів.
Пакети навмисно не змінюють активну конфігурацію робочого середовища.

```bash
# Універсальне встановлення з архіву вихідного коду
./install.sh --user
sudo ./install.sh --system

# Додавайте --activate лише для явної зміни активної конфігурації
sudo ./install.sh --system --activate
# Або окремо для компонентів:
sudo ./install.sh --system --component sddm --activate
sudo ./install.sh --system --component lockscreen --activate
```

Встановлення для користувача додає пакет екрана блокування, шпалери та заставку запуску.
Заставка вибирається окремо для кожного користувача: `./install.sh --user --component splash --activate`.
SDDM, Plymouth та системна заміна екрана блокування встановлюються із `--system`.
Екран завантаження описано в [`plymouth/README.md`](plymouth/README.md).
Інсталятори окремих компонентів залишаються сумісними обгортками над головним інсталятором.

Активація екрана блокування виконується системно (`sudo ./install.sh --system --component lockscreen --activate`), що інтегрує тему безпосередньо у системну оболонку Plasma із резервною копією оригіналу (`.lockscreen.orig`). Параметр `ShellPackage` у `plasmashellrc` не змінюється, завдяки чому робочий стіл, панелі завдань, віджети та трей залишаються на 100% неушкодженими. При деінсталяції (`sudo ./uninstall.sh --system`) оригінальний екран блокування повністю відновлюється.

Оновлення Plasma перезаписують стокові QML-файли оболонки, тому активація також встановлює `/usr/local/lib/pavver-kde6-themes/pavver-lockscreen-sync` і хук пакетного менеджера: `/etc/pacman.d/hooks/90-pavver-lockscreen.hook` на Arch або `/etc/apt/apt.conf.d/90-pavver-lockscreen` на Debian.
Після кожного оновлення хук повертає pavver і оновлює резервну копію стокових файлів.
Перевірити стан вручну: `/usr/local/lib/pavver-kde6-themes/pavver-lockscreen-sync --check`.


## Пакування

```bash
./scripts/package-source.sh
./scripts/package-deb.sh
./scripts/package-arch.sh
```

Складання для Debian і Arch створює окремі пакети компонентів, а також метапакет `pavver-kde6-themes`.
Пакет `pavver-plymouth` не входить до метапакета, бо Plymouth змінює initramfs і вмикається лише свідомо.
GitHub Actions перевіряє пакування під час надсилання змін і для запитів на злиття.
Тег, що відповідає `v$(cat VERSION)`, публікує всі пакети, архів вихідного коду та `SHA256SUMS` у GitHub Releases.

## Прев'ю в KDE

- SDDM читає `Screenshot=preview.png` і показує зображення в налаштуваннях екрана входу.
- Шпалери є нативним плагіном `Plasma/Wallpaper` і з'являються під назвою **Pavver Animated Wallpaper** у налаштуваннях стільниці та шпалер; релізний пакет також містить `preview.png`.
- Plasma 6.7 не має окремого засобу вибору сторонніх shell-пакетів екрана блокування.
  Його прев'ю постачаються для сторінки релізу й переглядачів пакетів, а активація виконується окремо для кожного користувача.
