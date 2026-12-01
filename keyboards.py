from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

JOBS = {
    "cook": {"title": "آشپز", "salary": 180},
    "driver": {"title": "راننده", "salary": 220},
    "builder": {"title": "کارگر ساختمانی", "salary": 260},
    "engineer": {"title": "مهندس", "salary": 380},
    "doctor": {"title": "پزشک", "salary": 450},
}


def main_menu() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="👤 پروفایل من", callback_data="profile")
    builder.button(text="💼 انتخاب شغل", callback_data="jobs")
    builder.button(text="🧰 رفتن به سر کار", callback_data="work")
    builder.button(text="🔋 استراحت", callback_data="rest")
    builder.adjust(2, 1, 1)
    return builder.as_markup()


def jobs_menu() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for key, job in JOBS.items():
        builder.button(
            text=f"{job['title']} — {job['salary']:,} سکه",
            callback_data=f"job:{key}",
        )
    builder.button(text="⬅️ بازگشت به منو", callback_data="menu")
    builder.adjust(1)
    return builder.as_markup()
