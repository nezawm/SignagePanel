<div dir="rtl">

# راهنمای گیت‌هاب و دیپلوی

## پوش به گیت‌هاب
در گیت‌هاب یک مخزن **Private** و خالی بسازید. سپس داخل پوشهٔ پروژه:

</div>

```
git init
git add .
git status
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/USERNAME/REPOSITORY.git
git push -u origin main
```

<div dir="rtl">

پیش از `commit` در خروجی `git status` مطمئن شوید `.env`، `secret.key`، `db.sqlite3`، `media` و فایل زیپ **وجود ندارند**.

## حالت ۱: سرور داخل محل (شبکهٔ داخلی)

</div>

```
git clone https://github.com/USERNAME/REPOSITORY.git
cd REPOSITORY
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py createsuperuser
python run.py
```

<div dir="rtl">

در لینوکس: `source .venv/bin/activate` و به‌جای `copy` از `cp` استفاده کنید.

## حالت ۲: سرور اینترنتی (VPS با Docker)
پیش‌نیاز: Docker و Docker Compose، دامنه‌ای که رکورد DNS آن به آی‌پی سرور اشاره کند، و باز بودن پورت‌های ۸۰ و ۴۴۳.

</div>

```
git clone https://github.com/USERNAME/REPOSITORY.git
cd REPOSITORY
cp .env.example .env
nano .env          # DOMAIN=tv.example.com
docker compose up -d --build
docker compose exec web python manage.py createsuperuser
```

<div dir="rtl">

- آدرس پنل `https://دامنه` و آدرس تلویزیون‌ها `https://دامنه/tv/` است.
- `HTTPS` و `ALLOWED_HOSTS` در Docker خودکار از `DOMAIN` تنظیم می‌شوند.
- لاگ‌ها: `docker compose logs -f web`

### به‌روزرسانی

</div>

```
git pull
docker compose up -d --build
```

<div dir="rtl">

### پشتیبان‌گیری
دیتابیس، رمز برنامه و فایل‌ها در volume هستند. برای کپی سازگار، سرویس را کوتاه متوقف کنید:

</div>

```
docker compose stop web
docker compose cp web:/data ./backups
docker compose start web
```

<div dir="rtl">

هرگز `docker compose down -v` را نزنید؛ داده‌ها پاک می‌شوند.

## پیش از قرار دادن روی اینترنت
- **محدودیت تلاش ناموفق برای ورود هنوز وجود ندارد** (ورود مدیر، تلویزیون و قفل هر تلویزیون). پیش از انتشار عمومی اضافه شود.
- فایل‌های آپلودی بدون ورود هم با آدرس مستقیمشان باز می‌شوند (آدرس‌ها تصادفی هستند).
- رمز مدیر و تلویزیون‌ها قوی باشد.
- فضای دیسک سرور را زیر نظر داشته باشید.
- پخش از سرور اینترنتی به اینترنت محل وابسته است و ویدیوها روی تلویزیون ذخیرهٔ دائمی نمی‌شوند.

</div>
