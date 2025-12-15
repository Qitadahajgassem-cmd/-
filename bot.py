import os
import sys
import subprocess
import asyncio
import tempfile
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# ========== التثبيت التلقائي للمكتبات ==========
def install_packages():
    """تثبيت المكتبات المطلوبة تلقائياً"""
    required = ['python-telegram-bot', 'yt-dlp']
    print("🔍 التحقق من المكتبات...")
    
    for package in required:
        try:
            __import__(package.replace('-', '_'))
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package} غير مثبت - جاري التثبيت...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", package, "--quiet"])
            print(f"✅ تم تثبيت {package}")
    
    print("✅ جميع المكتبات جاهزة!")

# تشغيل التثبيت أولاً
install_packages()

# ========== الآن قم باستيراد المكتبات بعد التثبيت ==========
import yt_dlp

# ========== إعدادات البوت ==========
# 🔑 ضع التوكن هنا (احصل عليه من @BotFather)
TOKEN = "7626618117:AAE5UrMsu9aNVQLIKTGkGBMj9JrHMZaetrk"

# إعدادات yt-dlp المحسنة
YTDL_OPTIONS = {
    'format': 'best[height<=720]/best[height<=480]/best',
    'outtmpl': '%(title).50s.%(ext)s',
    'quiet': True,
    'no_warnings': True,
    'noplaylist': True,
    'max_filesize': 100 * 1024 * 1024,  # 100MB
    'socket_timeout': 30,
    'retries': 3,
    
    # إعدادات خاصة بإنستغرام
    'extractor_args': {
        'instagram': {
            'format': 'best',
            'quiet': True,
            'no_warnings': True
        }
    },
    
    'http_headers': {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
}

# ========== أوامر البوت ==========
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """أمر /start"""
    await update.message.reply_text(
        "🎬 **بوت تحميل الفيديوهات**\n\n"
        "📥 أرسل رابط فيديو من:\n"
        "• YouTube\n• Instagram\n• TikTok\n\n"
        "⚡ سأحاول تحميله لك!"
    )

async def handle_video_url(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """معالجة رابط الفيديو"""
    url = update.message.text.strip()
    
    if not url:
        await update.message.reply_text("❌ الرابط فارغ!")
        return
    
    # إضافة https:// إذا لم يكن موجوداً
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    
    msg = await update.message.reply_text("🔍 جاري تحليل الرابط...")
    
    try:
        # استخراج معلومات الفيديو
        video_info = await extract_video_info(url)
        
        if not video_info:
            await msg.edit_text("❌ لم أتمكن من تحليل الرابط!")
            return
        
        # تحميل الفيديو
        filepath = await download_video(url)
        
        if not filepath or not os.path.exists(filepath):
            await msg.edit_text("❌ فشل التحميل!")
            return
        
        # التحقق من حجم الملف
        file_size = os.path.getsize(filepath)
        
        if file_size > 50 * 1024 * 1024:  # 50MB حد تيليجرام
            await msg.edit_text(f"⚠️ الملف كبير جداً ({file_size//1024//1024}MB) - الحد 50MB")
            os.remove(filepath)
            return
        
        # إرسال الملف
        with open(filepath, 'rb') as video_file:
            await update.message.reply_video(
                video_file,
                caption="✅ تم التحميل بنجاح!",
                supports_streaming=True
            )
        
        await msg.delete()
        
        # تنظيف الملف المؤقت
        os.remove(filepath)
        
    except Exception as e:
        error_msg = str(e)[:150]
        await msg.edit_text(f"❌ حدث خطأ:\n`{error_msg}`")

# ========== وظائف المساعدة ==========
async def extract_video_info(url: str):
    """استخراج معلومات الفيديو"""
    try:
        loop = asyncio.get_event_loop()
        
        def extract():
            with yt_dlp.YoutubeDL(YTDL_OPTIONS) as ydl:
                return ydl.extract_info(url, download=False)
        
        return await loop.run_in_executor(None, extract)
    except Exception:
        return None

async def download_video(url: str):
    """تحميل الفيديو"""
    try:
        # إنشاء مجلد مؤقت
        temp_dir = tempfile.mkdtemp()
        temp_file = os.path.join(temp_dir, 'video.mp4')
        
        download_opts = YTDL_OPTIONS.copy()
        download_opts['outtmpl'] = temp_file
        
        loop = asyncio.get_event_loop()
        
        def download():
            with yt_dlp.YoutubeDL(download_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                return ydl.prepare_filename(info)
        
        filepath = await loop.run_in_executor(None, download)
        return filepath if os.path.exists(filepath) else None
        
    except Exception:
        return None

# ========== تشغيل البوت ==========
def main():
    """الدالة الرئيسية"""
    # التحقق من التوكن
    if TOKEN == "ضع_توكن_البوت_هنا":
        print("\n" + "="*50)
        print("❌ **خطأ: لم تضيف توكن البوت!**")
        print("\n🔑 اتبع هذه الخطوات:")
        print("1. افتح تليجرام -> ابحث عن @BotFather")
        print("2. أرسل /newbot -> اختر اسم للبوت")
        print("3. انسخ التوكن -> الصقه في السطر 43")
        print("="*50)
        return
    
    try:
        # إنشاء تطبيق البوت
        application = Application.builder().token(TOKEN).build()
        
        # إضافة المعالجات
        application.add_handler(CommandHandler("start", start_command))
        application.add_handler(MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_video_url
        ))
        
        # بدء البوت
        print("\n" + "="*50)
        print("🤖 بوت تحميل الفيديوهات يعمل الآن!")
        print("📱 افتح تليجرام وابحث عن بوتك")
        print("🔗 أرسل /start للبدء")
        print("="*50)
        
        application.run_polling(allowed_updates=Update.ALL_TYPES)
        
    except Exception as e:
        print(f"\n❌ خطأ في تشغيل البوت: {e}")
        print("\n🔧 حاول:")
        print("1. تحديث pip: python -m pip install --upgrade pip")
        print("2. إعادة تثبيت المكتبات: pip install --upgrade python-telegram-bot yt-dlp")

if __name__ == '__main__':
    main()