import asyncio
import time

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select

from app.config import BOT_TOKEN
from app.db import SessionLocal, close_db, init_db
from app.keyboards import JOBS, jobs_menu, main_menu
from app.models import Player

router = Router()
WORK_COOLDOWN_SECONDS = 60
WORK_ENERGY_COST = 10


async def get_or_create_player(user) -> Player:
    async with SessionLocal() as session:
        player = await session.scalar(
            select(Player).where(Player.telegram_id == user.id)
        )
        if player is None:
            player = Player(
                telegram_id=user.id,
                username=user.username,
                full_name=user.full_name or "بازیکن",
            )
            session.add(player)
            await session.commit()
            await session.refresh(player)
        return player


async def profile_text(user_id: int) -> str:
    async with SessionLocal() as session:
        player = await session.scalar(
            select(Player).where(Player.telegram_id == user_id)
        )
        if player is None:
            return "شخصیتت پیدا نشد. دوباره /start را بزن."
        job_title = JOBS.get(
            player.job_key, {"title": "بدون شغل"}
        )["title"]
        return (
            f"👤 <b>{player.full_name}</b>\n"
            f"⭐ سطح: {player.level}\n"
            f"💰 موجودی: {player.balance:,} سکه\n"
            f"🔋 انرژی: {player.energy}/100\n"
            f"💼 شغل: {job_title}"
        )


async def work_for_player(user_id: int) -> str:
    now = time.time()
    async with SessionLocal() as session:
        player = await session.scalar(
            select(Player).where(Player.telegram_id == user_id)
        )
        if player is None:
            return "اول با /start شخصیتت را بساز."

        elapsed = now - player.last_work_at
        if elapsed < WORK_COOLDOWN_SECONDS:
            remaining = int(WORK_COOLDOWN_SECONDS - elapsed)
            return f"⏳ کمی استراحت کن؛ {remaining} ثانیه دیگر دوباره می‌توانی کار کنی."

        if player.energy < WORK_ENERGY_COST:
            return "🔋 انرژی کافی نداری. از دکمه استراحت استفاده کن."

        job = JOBS.get(player.job_key)
        if job is None:
            return "💼 اول از منوی شغل‌ها یک شغل انتخاب کن."

        player.balance += job["salary"]
        player.energy -= WORK_ENERGY_COST
        player.last_work_at = now
        await session.commit()

        return (
            f"✅ شیفت کاری تمام شد!\n"
            f"💼 شغل: {job['title']}\n"
            f"💵 درآمد این شیفت: {job['salary']:,} سکه\n"
            f"💰 موجودی جدید: {player.balance:,} سکه\n"
            f"🔋 انرژی باقی‌مانده: {player.energy}/100"
        )


@router.message(CommandStart())
async def start_handler(message: Message) -> None:
    await get_or_create_player(message.from_user)
    await message.answer(
        "🌍 <b>به REAL LIFE WORLD خوش آمدی!</b>\n\n"
        "زندگی مجازی تو از اینجا شروع می‌شود. یک شغل انتخاب کن، "
        "کار کن و در دنیای مشترک پیشرفت کن.\n\n"
        "🎁 موجودی شروع: ۱٬۰۰۰ سکه",
        reply_markup=main_menu(),
    )


@router.message(Command("menu"))
async def menu_command(message: Message) -> None:
    await get_or_create_player(message.from_user)
    await message.answer("🏙 منوی اصلی:", reply_markup=main_menu())


@router.message(Command("profile"))
async def profile_command(message: Message) -> None:
    await get_or_create_player(message.from_user)
    await message.answer(
        await profile_text(message.from_user.id),
        parse_mode="HTML",
        reply_markup=main_menu(),
    )


@router.message(Command("jobs"))
async def jobs_command(message: Message) -> None:
    await get_or_create_player(message.from_user)
    await message.answer("💼 شغل موردنظرت را انتخاب کن:", reply_markup=jobs_menu())


@router.message(Command("work"))
async def work_command(message: Message) -> None:
    await get_or_create_player(message.from_user)
    await message.answer(
        await work_for_player(message.from_user.id),
        reply_markup=main_menu(),
    )


@router.callback_query(F.data == "menu")
async def menu_callback(callback: CallbackQuery) -> None:
    await callback.answer()
    await callback.message.edit_text("🏙 منوی اصلی:", reply_markup=main_menu())


@router.callback_query(F.data == "profile")
async def profile_callback(callback: CallbackQuery) -> None:
    await callback.answer()
    await callback.message.edit_text(
        await profile_text(callback.from_user.id),
        parse_mode="HTML",
        reply_markup=main_menu(),
    )


@router.callback_query(F.data == "jobs")
async def jobs_callback(callback: CallbackQuery) -> None:
    await callback.answer()
    await callback.message.edit_text(
        "💼 یکی از شغل‌های زیر را انتخاب کن:",
        reply_markup=jobs_menu(),
    )


@router.callback_query(F.data.startswith("job:"))
async def choose_job_callback(callback: CallbackQuery) -> None:
    job_key = callback.data.split(":", 1)[1]
    if job_key not in JOBS:
        await callback.answer("این شغل معتبر نیست.", show_alert=True)
        return

    async with SessionLocal() as session:
        player = await session.scalar(
            select(Player).where(Player.telegram_id == callback.from_user.id)
        )
        if player is None:
            await callback.answer("ابتدا /start را بزن.", show_alert=True)
            return
        player.job_key = job_key
        await session.commit()

    await callback.answer("شغل با موفقیت انتخاب شد.")
    await callback.message.edit_text(
        f"✅ شغل تو شد: {JOBS[job_key]['title']}\n"
        "برای شروع کار از منوی اصلی گزینه «رفتن به سر کار» را بزن.",
        reply_markup=main_menu(),
    )


@router.callback_query(F.data == "work")
async def work_callback(callback: CallbackQuery) -> None:
    await callback.answer()
    await callback.message.edit_text(
        await work_for_player(callback.from_user.id),
        reply_markup=main_menu(),
    )


@router.callback_query(F.data == "rest")
async def rest_callback(callback: CallbackQuery) -> None:
    async with SessionLocal() as session:
        player = await session.scalar(
            select(Player).where(Player.telegram_id == callback.from_user.id)
        )
        if player is None:
            await callback.answer("ابتدا /start را بزن.", show_alert=True)
            return
        restored = min(100 - player.energy, 25)
        player.energy += restored
        await session.commit()

    await callback.answer("انرژی بازیابی شد.")
    await callback.message.edit_text(
        f"🔋 {restored} واحد انرژی بازیابی شد.\n"
        f"انرژی فعلی: {player.energy}/100",
        reply_markup=main_menu(),
    )


async def main() -> None:
    await init_db()
    bot = Bot(token=BOT_TOKEN)
    dispatcher = Dispatcher()
    dispatcher.include_router(router)
    try:
        await dispatcher.start_polling(bot)
    finally:
        await bot.session.close()
        await close_db()


if __name__ == "__main__":
    asyncio.run(main())
