import os
import random
import string
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

from dotenv import load_dotenv
from playwright.sync_api import sync_playwright, Page, Locator

# =========================
# Логирование
# =========================
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# =========================
# Конфигурация
# =========================
APP_URL = "https://demo-rubie.jetfin.kz/applications/147491/edit?index_url=%2Fapplications%3Fcreation_date_start%3D09.08.2024%26status%3Dreceived"
LIST_URL = "https://demo-rubie.jetfin.kz/applications?creation_date_start=09.08.2024&status=received"
SIGN_IN_URL = "https://demo-rubie.jetfin.kz/sign_in"
STATE_PATH = os.path.join(os.path.expanduser("~"), ".playwright_state_jetfin.json")

load_dotenv()
LOGIN = os.getenv("LOGIN")
PASSWORD = os.getenv("PASSWORD")

# === Фиксированные данные ===
FIXED_INCOME = "500000"
FIXED_REGION_DECLARED = "г. Алматы"
FIXED_CITY_DECLARED = "Алматы"
FIXED_ADDR_DECLARED = "ул. Толе би"
FIXED_BLD_DECLARED = "10"
FIXED_APT_DECLARED = "25"
FIXED_WORKPLACE = "Мого"
FIXED_WORK_POSITION = "Специалист"
FIXED_SELLER_IIN = "850004319792"
FIXED_SELLER_PHONE = "+77071328393"

DEFAULT_BRANCH_LABEL = "Алматы - на Толе би"
DEFAULT_BANK_LABEL = "АО Народный Банк Казахстана"
DEFAULT_ENGINE_POWER = "2.0"
DEFAULT_FUEL_LABEL = "Бензин"
DEFAULT_BODY_TYPE = "Седан"
DEFAULT_GEARBOX_TYPE = "автоматическая"

# =========================
# Dataclasses
# =========================
@dataclass
class ClientData:
    email: str
    phone2: str
    phone_note: str
    phone_note2: str
    passport_issue: str
    passport_expire: str
    passport_number: str
    place_of_birth: str
    income: str
    start_date: str


@dataclass
class SellerData:
    name: str
    address: str
    authorized_person: str
    position: str
    iin: str
    phone: str


@dataclass
class CarData:
    vin: str
    plate: str
    plate_new: str
    tech_passport: str
    tech_passport_new: str
    engine_num: str
    year: str
    weight: str
    mileage: str


@dataclass
class EmploymentData:
    workplace: str
    position: str
    employment_type: str
    education_type: str


@dataclass
class InsuranceData:
    transfer_date: str


# =========================
# Генераторы
# =========================
def gen_email() -> str:
    return f"test{''.join(random.choices(string.ascii_lowercase + string.digits, k=6))}@gmail.com"


def gen_kz_phone_707() -> str:
    # +7 707 + 7 случайных цифр, например +77071323745
    # ВАЖНО: изначально использовался формат "707xxxxxxx" без +7,
    # если маска ожидает именно такой формат — верни старую логику.
    return "707" + "".join(random.choices(string.digits, k=7))


def gen_note() -> str:
    return random.choice(["Арман - друг", "Алина - жена", "Коллега", "Сосед", "Брат"])


def gen_passport_dates() -> tuple[str, str]:
    issue = datetime.today().date() - timedelta(days=1)
    expire = issue.replace(year=issue.year + 10)
    return issue.strftime("%d.%m.%Y"), expire.strftime("%d.%m.%Y")


def gen_passport_number() -> str:
    return "04" + "".join(random.choices(string.digits, k=7))


def gen_place_of_birth() -> str:
    return random.choice(["Алматы", "Астана", "Шымкент", "Караганда", "Актобе"])


def gen_vin() -> str:
    """Простой генератор VIN (17 символов, без I/O/Q)."""
    chars = "ABCDEFGHJKLMNPRSTUVWXYZ0123456789"
    return "".join(random.choices(chars, k=17))


def gen_kz_plate() -> str:
    """Номер вроде 123ABC02."""
    letters = "ABEKMHOPCTYX"
    digits = string.digits
    return (
        "".join(random.choices(digits, k=3))
        + "".join(random.choices(letters, k=3))
        + "".join(random.choices(digits, k=2))
    )


def gen_tech_passport_number() -> str:
    return "".join(random.choices(string.digits, k=9))


def gen_engine_number() -> str:
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=10))


def gen_car_year() -> str:
    return str(random.randint(2014, 2022))


# =========================
# Хелперы Playwright
# =========================
def ensure_visible(locator: Locator) -> None:
    locator.wait_for(state="visible", timeout=1000)
    try:
        locator.scroll_into_view_if_needed(timeout=1000)
    except Exception:
        pass


def press_select_all(page: Page) -> None:
    """Выделить весь текст, учитывая Mac/Windows."""
    for key in ("Meta+A", "Control+A"):
        try:
            page.keyboard.press(key)
        except Exception:
            # В случае, если платформа не поддерживает такую комбинацию
            continue


def clear_field(page: Page, locator: Locator) -> None:
    ensure_visible(locator)
    locator.click()
    press_select_all(page)
    page.keyboard.press("Backspace")


def set_date_textbox(page: Page, role_name_substr: str, date_str: str) -> None:
    tb = page.get_by_role("textbox", name=role_name_substr, exact=False).first
    ensure_visible(tb)
    tb.click()
    press_select_all(page)
    page.keyboard.press("Backspace")
    tb.type(date_str, delay=20)
    try:
        tb.evaluate(
            """
            (el, v) => {
                el.value = v;
                el.dispatchEvent(new Event('input', {bubbles:true}));
                el.dispatchEvent(new Event('change', {bubbles:true}));
            }
            """,
            date_str,
        )
    except Exception:
        pass
    try:
        page.keyboard.press("Escape")
    except Exception:
        pass


def fill_by_role_name(page: Page, role: str, name_substr: str, value: str) -> None:
    el = page.get_by_role(role, name=name_substr, exact=False).first
    clear_field(page, el)
    el.fill(str(value))


def select_option_safe(
    locator: Locator,
    *,
    label: Optional[str] = None,
    value: Optional[str] = None
) -> None:
    ensure_visible(locator)

    if label is not None:
        try:
            locator.select_option(label=label)
            return
        except Exception:
            pass

    if value is not None:
        try:
            locator.select_option(value=value)
            return
        except Exception:
            pass

    raise RuntimeError(
        "Не удалось выбрать опцию (label={0}, value={1})".format(label, value)
    )
def select_option_safe(
    locator: Locator,
    *,
    label: Optional[str] = None,
    value: Optional[str] = None
) -> None:
    ensure_visible(locator)

    if label is not None:
        try:
            locator.select_option(label=label)
            return
        except Exception:
            pass

    if value is not None:
        try:
            locator.select_option(value=value)
            return
        except Exception:
            pass

    raise RuntimeError(
        "Не удалось выбрать опцию (label={0}, value={1})".format(label, value)
    )


def select_combo_by_text(page: Page, combo_name_substr: str, option_text: str) -> None:
    combo = page.get_by_role("combobox", name=combo_name_substr, exact=False).first
    try:
        select_option_safe(combo, label=option_text, value=option_text)
        return
    except RuntimeError:
        pass

    combo.click()
    page.get_by_role("option", name=option_text, exact=False).first.click()


def select_any_option_in_combo(page: Page, combo_name_substr: str) -> None:
    combo = page.get_by_role("combobox", name=combo_name_substr, exact=False).first
    ensure_visible(combo)
    combo.click()
    opt = page.get_by_role("option").first
    ensure_visible(opt)
    opt.click()


def fill_masked_input(page: Page, locator: Locator, text: str, type_delay: int = 40) -> None:
    """Надёжно заполняет инпут с маской: очищает, затем печатает посимвольно."""
    ensure_visible(locator)
    locator.click()
    press_select_all(page)
    page.keyboard.press("Backspace")
    for ch in str(text):
        page.keyboard.type(ch, delay=type_delay)
    try:
        locator.evaluate(
            """
            el => {
                el.dispatchEvent(new Event('input', {bubbles:true}));
                el.dispatchEvent(new Event('change', {bubbles:true}));
            }
            """
        )
    except Exception:
        pass


def fill_phone(page: Page, locator: Locator, phone: str) -> None:
    fill_masked_input(page, locator, phone, type_delay=35)


def fill_iin(page: Page, locator: Locator, iin: str) -> None:
    digits = "".join(ch for ch in str(iin) if ch.isdigit())
    fill_masked_input(page, locator, digits, type_delay=35)


def click_bottom_save_and_wait(page: Page) -> None:
    try:
        page.evaluate(
            "document.activeElement && document.activeElement.blur && document.activeElement.blur()"
        )
    except Exception:
        pass
    try:
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    except Exception:
        pass

    save_btn = page.get_by_role("button", name="Save").last
    try:
        save_btn.scroll_into_view_if_needed()
    except Exception:
        pass

    with page.expect_response(
        lambda r: ("/applications/" in r.url)
        and (r.request.method in ["PATCH", "PUT", "POST"]),
        timeout=30000,
    ):
        try:
            save_btn.click()
        except Exception:
            page.locator('[title="Save"]').last.click()

    page.wait_for_load_state("networkidle", timeout=20000)
    page.reload(wait_until="domcontentloaded")
    page.wait_for_load_state("networkidle", timeout=20000)


def click_checkbox_label(page: Page, text: str) -> None:
    try:
        label = page.get_by_text(text, exact=False).first
        ensure_visible(label)
        label.click()
    except Exception as e:
        logger.warning("Не удалось кликнуть по тексту чекбокса '%s': %s", text, e)


# =========================
# Логин и сессия
# =========================
def do_login(page: Page) -> None:
    if not (LOGIN and PASSWORD):
        raise RuntimeError("LOGIN / PASSWORD не заданы в .env")

    logger.info("Открываем страницу логина")
    page.goto(SIGN_IN_URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_selector("#email:visible", timeout=15000)
    page.locator("#email").fill(LOGIN)

    page.wait_for_selector('input[type="password"]:visible', timeout=15000)
    page.locator('input[type="password"]:visible').first.fill(PASSWORD)

    try:
        page.get_by_role("button", name="Sign in").click(timeout=3000)
    except Exception:
        page.locator('button[type="submit"], input[type="submit"], input[name="commit"]').first.click()

    page.wait_for_load_state("networkidle", timeout=30000)
    logger.info("Логин завершён")


def ensure_session_and_open(page: Page, app_url: str, list_url: str) -> None:
    logger.info("Открываем список заявок")
    page.goto(list_url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_load_state("networkidle")

    if "sign_in" in page.url.lower():
        logger.info("Не залогинены, выполняем логин")
        do_login(page)
        page.goto(list_url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_load_state("networkidle")

    if "sign_in" in page.url.lower():
        raise RuntimeError(
            "После логина редиректит обратно на sign_in (проверь VPN или доступ)."
        )

    logger.info("Открываем заявку %s", app_url)
    page.goto(app_url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_load_state("networkidle")
    page.wait_for_selector("form", timeout=10000)


def create_or_restore_session(p) -> tuple:
    context_kwargs = dict(locale="ru-RU", timezone_id="Asia/Almaty")
    if os.path.exists(STATE_PATH):
        context_kwargs["storage_state"] = STATE_PATH

    browser = p.chromium.launch(headless=False)
    context = browser.new_context(**context_kwargs)
    page = context.new_page()

    try:
        ensure_session_and_open(page, APP_URL, LIST_URL)
    except Exception as e:
        logger.info("Перелогиниваемся: %s", e)
        context.close()
        context = browser.new_context(locale="ru-RU", timezone_id="Asia/Almaty")
        page = context.new_page()
        do_login(page)
        context.storage_state(path=STATE_PATH)
        ensure_session_and_open(page, APP_URL, LIST_URL)

    return browser, page


# =========================
# Заполнение секций
# =========================
def fill_client_section(page: Page, client: ClientData) -> None:
    logger.info("Заполняем данные клиента")

    # Электронная почта
    fill_by_role_name(page, "textbox", "Электронная почта клиента [4]", client.email)

    # Телефон клиента 2
    phone2_input = page.locator("#resource_client_phone2")
    ensure_visible(phone2_input)
    phone2_input.click()
    phone2_input.type(client.phone2)

    fill_by_role_name(page, "textbox", "Телефон клиента -  примечание [85]", client.phone_note)
    fill_by_role_name(page, "textbox", "Телефон клиента 2 - примечание [84]", client.phone_note2)

    # Статус супруга
    try:
        page.locator("#resource_client_spouse_status").select_option("civil_marriage")
    except Exception:
        logger.warning("Не удалось выбрать статус супруга")

    # Паспортные данные
    set_date_textbox(page, "Дата выдачи паспорта", client.passport_issue)
    set_date_textbox(page, "Дата окончания паспорта", client.passport_expire)
    fill_by_role_name(page, "textbox", "Номер документа [client-passport-num", client.passport_number)
    fill_by_role_name(page, "textbox", "Место рождения", client.place_of_birth)

    # Подтвержденный доход клиента
    income_tb = page.get_by_role("textbox", name="Подтвержденный доход клиента [139]", exact=False).first
    clear_field(page, income_tb)
    income_tb.type(client.income, delay=20)

    # Дата начала срока
    set_date_textbox(page, "Начало срока [16f]", client.start_date)

    # Адрес прописки
    region_input = page.locator("#resource_client_region_declared")
    ensure_visible(region_input)
    region_input.click()
    region_input.fill(FIXED_REGION_DECLARED)
    region_input.press("Tab")

    city_combo = page.get_by_role("combobox", name="Город прописки [client-address-declar")
    ensure_visible(city_combo)
    city_combo.click()
    city_combo.fill(FIXED_CITY_DECLARED)
    city_combo.press("Tab")

    fill_by_role_name(page, "textbox", "Адрес прописки клиента [5d]", FIXED_ADDR_DECLARED)
    fill_by_role_name(page, "textbox", "Номер дома (прописка) [client-addres", FIXED_BLD_DECLARED)
    fill_by_role_name(page, "textbox", "Номер квартиры (прописка) [client-add", FIXED_APT_DECLARED)


def fill_seller_section(page: Page, seller: SellerData) -> None:
    logger.info("Заполняем данные продавца")

    fill_by_role_name(page, "textbox", "Имя [39]", seller.name)
    fill_by_role_name(page, "textbox", "Адрес продавца [42]", seller.address)
    fill_by_role_name(page, "textbox", "Лицо уполномочившее продавца [45]", seller.authorized_person)
    fill_by_role_name(page, "textbox", "Должность продавца [46]", seller.position)

    iin_input = page.get_by_role("textbox", name="ИИН Продавца [40]").first
    fill_iin(page, iin_input, seller.iin)

    seller_phone_input = page.get_by_role("textbox", name="Телефон [43]").first
    fill_phone(page, seller_phone_input, seller.phone)


def fill_car_section(page: Page, car: CarData) -> None:
    logger.info("Заполняем данные автомобиля")

    fill_by_role_name(page, "textbox", "Госномер [60]", car.plate)
    fill_by_role_name(page, "textbox", "Госномер после перерегистрации", car.plate_new)

    # Марка авто – выбираем 2014 через <select>, привязанный к label
    try:
        brand_select = page.get_by_label("Марка авто [24]", exact=False)
        ensure_visible(brand_select)
        brand_select.select_option(label="2014")
        logger.info("Марка авто: 2014")
    except Exception as e:
        logger.warning("Не удалось выбрать марку '2014': %s", e)

    # Модель – X6 XDRIVE 50I
    try:
        model_select = page.get_by_label("Модель [25]", exact=False)
        ensure_visible(model_select)
        model_select.select_option(label="X6 XDRIVE 50I")
        logger.info("Модель авто: X6 XDRIVE 50I")
    except Exception as e:
        logger.warning("Не удалось выбрать модель 'X6 XDRIVE 50I': %s", e)

    fill_by_role_name(page, "textbox", "Пробег [120]", car.mileage)
    fill_by_role_name(page, "textbox", "VIN Код [26]", car.vin)

    # дублируем в локальный VIN, если есть
    try:
        fill_by_role_name(page, "textbox", "Vehicle local vin [26a]", car.vin)
    except Exception:
        pass

    fill_by_role_name(page, "textbox", "Номер Техпаспорта [61]", car.tech_passport)
    fill_by_role_name(page, "textbox", "Техпаспорт после перерегистрации", car.tech_passport_new)
    fill_by_role_name(page, "textbox", "Номер двигателя", car.engine_num)

    # Год выпуска – как правило combobox
    try:
        select_combo_by_text(page, "Год Выпуска [27]", car.year)
    except Exception:
        fill_by_role_name(page, "textbox", "Год Выпуска [27]", car.year)

    fill_by_role_name(page, "textbox", "Вес автомобиля [29]", car.weight)
    fill_by_role_name(page, "textbox", "Мощность двигателя [30]", DEFAULT_ENGINE_POWER)

    # Тип кузова
    try:
        select_combo_by_text(page, "Тип кузова автомобиля", DEFAULT_BODY_TYPE)
    except Exception:
        logger.warning("Не удалось выбрать тип кузова '%s'", DEFAULT_BODY_TYPE)

    # Коробка передач
    try:
        select_combo_by_text(page, "Тип коробки передач", DEFAULT_GEARBOX_TYPE)
    except Exception:
        logger.warning("Не удалось выбрать коробку '%s'", DEFAULT_GEARBOX_TYPE)

    # Цвет автомобиля
    fill_by_role_name(page, "textbox", "Цвет автомобиля [28]", "Белый")


def fill_employment_section(page: Page, employment: EmploymentData) -> None:
    logger.info("Заполняем данные о занятости")

    fill_by_role_name(page, "textbox", "Место работы [83, 83-optional]", employment.workplace)

    employment_type_select = page.locator("#resource_client_employment_type")
    employment_type_select.wait_for(state="visible")
    employment_type_select.select_option(employment.employment_type)

    education_type_select = page.locator("#resource_client_education_type")
    education_type_select.wait_for(state="visible")
    education_type_select.select_option(employment.education_type)

    page.locator('input[name="resource[client_work_position]"]').fill(employment.position)

    page.locator("#resource_company_id").select_option(label=DEFAULT_BRANCH_LABEL)
    page.locator("#resource_agreement_bank_id").select_option(label=DEFAULT_BANK_LABEL)

    # Чекбокс "Адрес совпадает с пропиской"
    try:
        checkbox = page.get_by_role("checkbox", name="Адрес совпадает с пропиской")
        if not checkbox.is_checked():
            checkbox.check()
    except Exception:
        logger.warning("Не удалось отметить галочку 'Адрес совпадает с пропиской'")


def fill_insurance_section(page: Page, insurance: InsuranceData) -> None:
    logger.info("Заполняем страховую часть")

    click_checkbox_label(page, "Add premium to principal")
    click_checkbox_label(page, "Apply insurance")
    set_date_textbox(page, "Дата Денежного перевода", insurance.transfer_date)
    click_checkbox_label(page, "Первоначальный взнос будет переведен напрямую продавцу")


# =========================
# Генерация структур данных
# =========================
def generate_client_data() -> ClientData:
    passport_issue, passport_expire = gen_passport_dates()
    start_date = datetime.today().strftime("%d.%m.%Y")
    return ClientData(
        email=gen_email(),
        phone2=gen_kz_phone_707(),
        phone_note=gen_note(),
        phone_note2=gen_note(),
        passport_issue=passport_issue,
        passport_expire=passport_expire,
        passport_number=gen_passport_number(),
        place_of_birth=gen_place_of_birth(),
        income=FIXED_INCOME,
        start_date=start_date,
    )


def generate_seller_data() -> SellerData:
    return SellerData(
        name="тест т",
        address="Желтоксан 22",
        authorized_person="тест т",
        position=FIXED_WORK_POSITION,
        iin=FIXED_SELLER_IIN,
        phone=FIXED_SELLER_PHONE,
    )


def generate_car_data() -> CarData:
    vin = gen_vin()
    return CarData(
        vin=vin,
        plate=gen_kz_plate(),
        plate_new=gen_kz_plate(),
        tech_passport=gen_tech_passport_number(),
        tech_passport_new=gen_tech_passport_number(),
        engine_num=gen_engine_number(),
        year=gen_car_year(),
        weight=str(random.randint(1200, 2200)),
        mileage=str(random.randint(10000, 250000)),
    )


def generate_employment_data() -> EmploymentData:
    return EmploymentData(
        workplace=FIXED_WORKPLACE,
        position=FIXED_WORK_POSITION,
        employment_type="employee",
        education_type="higher",
    )


def generate_insurance_data(start_date: str) -> InsuranceData:
    return InsuranceData(transfer_date=start_date)


# =========================
# Основной сценарий
# =========================
def run_scenario(page: Page) -> None:
    client = generate_client_data()
    seller = generate_seller_data()
    car = generate_car_data()
    employment = generate_employment_data()
    insurance = generate_insurance_data(client.start_date)

    fill_client_section(page, client)
    fill_seller_section(page, seller)
    fill_car_section(page, car)
    fill_employment_section(page, employment)
    fill_insurance_section(page, insurance)

    logger.info("Поля заполнены — сохраняем нижней кнопкой…")
    click_bottom_save_and_wait(page)
    logger.info("Нижний Save отработал, страница перезагружена.")

    # выводим возможные ошибки валидации
    try:
        alert = page.locator(".alert, .alert-danger, .ui.negative.message").first
        if alert.is_visible():
            logger.warning("Сообщение системы: %s", alert.inner_text())
    except Exception:
        pass


def main() -> None:
    with sync_playwright() as p:
        browser, page = create_or_restore_session(p)
        try:
            run_scenario(page)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
