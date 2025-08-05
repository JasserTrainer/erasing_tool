from django.shortcuts import render
from django.http import HttpResponse
from contextlib import nullcontext
from django.template import loader
from django.views.decorators.csrf import csrf_exempt
from django.views import View
from django.shortcuts import redirect
import pymongo
import hashlib
from django.contrib.messages import constants as messages
from django.contrib import messages
import os
import subprocess
from django.http import JsonResponse
from urllib.parse import unquote as urlunquote
from datetime import datetime
import time
import re
import pyewf

def hash_password(password):
    # Use SHA-512 for hashing
    sha512 = hashlib.sha512()

    # Update the hash object with the password bytes
    sha512.update(password.encode('utf-8'))

    # Get the hexadecimal representation of the hash
    hashed_password = sha512.hexdigest()

    return hashed_password
def SignIn(request):
    return render(request, 'signin.html')
@csrf_exempt
def LoginOperation(request):
    if request.method == 'POST':
        email = request.POST.get("email")
        password = request.POST.get("password")

        client = pymongo.MongoClient("mongodb+srv://shaimaaahmad135:CmCkK7iAUH1lVPCd@cluster0.lb4ve1f.mongodb.net/erasingTools?retryWrites=true&w=majority")
        db = client["erasingTools"]
        users = db["Users"]

        user = users.find_one({"email": email})

        if user:
            hashed_input_password = hash_password(password)
            if user["password"] == hashed_input_password:
                request.session['fav'] = user['email']
                return redirect("http://127.0.0.1:8000/account")
            else:
                messages.error(request, "كلمة المرور غير صحيحة.")
                return redirect('signin')
        else:
            messages.error(request, "البريد الإلكتروني غير مسجل.")
            return redirect('signin')
    return HttpResponse("Method not allowed", status=405)
def SignUp(request):
    return render(request, 'signup.html')
@csrf_exempt
def Register_Request(request):
    if request.method == 'POST':
        first_name = request.POST.get("first_name")
        last_name = request.POST.get("last_name")
        full_name = f"{first_name} {last_name}"
        email = request.POST.get("email")
        password = request.POST.get("password")
        confirm_password = request.POST.get("confirm_password")

        encKey = hash_password(email)
        encPassword = hash_password(password)

        client = pymongo.MongoClient("mongodb+srv://shaimaaahmad135:CmCkK7iAUH1lVPCd@cluster0.lb4ve1f.mongodb.net/PasswordManger?retryWrites=true&w=majority")
        db = client["erasingTools"]
        users = db["Users"]

        # تحقق من وجود الحساب
        if users.find_one({"email": email}):
            messages.error(request, "البريد الإلكتروني مستخدم مسبقًا.")
            return redirect("signup")

        # تحقق من تطابق كلمة السر
        if password != confirm_password:
            messages.error(request, "كلمتا المرور غير متطابقتين.")
            return redirect("signup")

        # تحقق من قوة كلمة السر
        if not re.fullmatch(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*#?&])[A-Za-z\d@$!%*#?&]{8,}$', password):
            messages.error(request, "كلمة المرور يجب أن تحتوي على 8 أحرف على الأقل، تشمل حرف كبير، صغير، رقم، ورمز.")
            return redirect("signup")

        # إنشاء الحساب
        user_data = {
            "email": email,
            "password": encPassword,
            "Full Name": full_name,
            "EncryiptionKey": encKey
        }

        users.insert_one(user_data)
        messages.success(request, "تم إنشاء الحساب بنجاح! يمكنك تسجيل الدخول الآن.")
        return redirect("signin")

    return HttpResponse("Invalid request method.", status=405)
@csrf_exempt
def Dashboard(request):
    email = request.session.get('fav')
    if not email:
        return redirect("http://127.0.0.1:8000/")

    client = pymongo.MongoClient("mongodb+srv://shaimaaahmad135:CmCkK7iAUH1lVPCd@cluster0.lb4ve1f.mongodb.net/erasingTools?retryWrites=true&w=majority")
    db = client["erasingTools"]
    users_col = db["Users"]
    history_col = db["History"]

    # سجل آخر دخول الآن
    users_col.update_one({"email": email}, {"$set": {
        "last_login": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }})

    user = users_col.find_one({"email": email})

    # إذا الطلب POST: حدث الاسم أو كلمة السر
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        password = request.POST.get('password')

        full_name = f"{first_name} {last_name}".strip()
        updates = {"Full Name": full_name}
        if password:
            updates["password"] = hash_password(password)

        users_col.update_one({"email": email}, {"$set": updates})
        return redirect("http://127.0.0.1:8000/account")

    # إحصائيات
    total_recovered = history_col.count_documents({"email": email, "action": "recovery"})
    total_erased = history_col.count_documents({"email": email, "action": "erase"})
    last_login = user.get("last_login", "N/A")

    full_name = user.get("Full Name", "")
    first_name = full_name.split()[0] if full_name else ""
    last_name = full_name.split()[1] if len(full_name.split()) > 1 else ""

    context = {
        "user": {
            "first_name": first_name,
            "last_name": last_name,
            "email": email
        },
        "total_recovered": total_recovered,
        "total_erased": total_erased,
        "last_login": last_login,
    }

    return render(request, 'dashboard.html', context)


@csrf_exempt
def update_profile(request):
    if request.method == 'POST':
        email = request.session.get('fav')
        if not email:
            return redirect("http://127.0.0.1:8000/")

        client = pymongo.MongoClient("mongodb+srv://shaimaaahmad135:CmCkK7iAUH1lVPCd@cluster0.lb4ve1f.mongodb.net/erasingTools?retryWrites=true&w=majority")
        db = client["erasingTools"]
        users_col = db["Users"]

        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        password = request.POST.get('password')

        updates = {"Full Name": f"{first_name} {last_name}".strip()}

        if password:
            updates["password"] = hash_password(password)

        users_col.update_one({"email": email}, {"$set": updates})

        return redirect("http://127.0.0.1:8000/account")

    return HttpResponse("Method not allowed", status=405)

def History(request):
    # Check if user is logged in
    email = request.session.get('fav')
    if not email:
        return redirect("http://127.0.0.1:8000/")  # Redirect to login if not logged in

    # Connect to MongoDB
    client = pymongo.MongoClient("mongodb+srv://shaimaaahmad135:CmCkK7iAUH1lVPCd@cluster0.lb4ve1f.mongodb.net/erasingTools?retryWrites=true&w=majority")
    db = client["erasingTools"]
    history_col = db["History"]

    # Fetch and prepare history data filtered by user email
    history_docs = history_col.find({"email": email}).sort("date", -1)
    history_data = []
    for doc in history_docs:
        history_data.append({
            'date': doc.get('date', ''),
            'time': doc.get('time', ''),
            'type': doc.get('action', ''),  # use 'action' if you store type as 'recovery' or 'erase'
            'file_amount': doc.get('file_amount', 0),
            'duration': doc.get('duration', ''),
        })

    # Render the template with history data
    context = {
        'history': history_data
    }
    return render(request, 'history.html', context)

def erasing(request):
        template = loader.get_template('erasing.html')
        return HttpResponse(template.render())

def Recovery(request):
        template = loader.get_template('recovery.html')
        return HttpResponse(template.render())


def secure_erase_view(request):
    path = request.GET.get('file_path')
    passes = 33  # عدد مرات الكتابة العشوائية

    if not path:
        return JsonResponse({"error": "يرجى تحديد المسار."}, status=400)

    if not os.path.exists(path):
        return JsonResponse({"error": f"{path} غير موجود."}, status=404)

    try:
        start_time = time.time()

        def overwrite_file(file_path, passes):
            with open(file_path, "r+b") as f:
                length = os.path.getsize(file_path)
                for i in range(passes):
                    f.seek(0)
                    f.write(os.urandom(length))
                    f.flush()
                    os.fsync(f.fileno())

        email = request.session.get('fav')

        if os.path.isfile(path):
            overwrite_file(path, passes)
            os.remove(path)

            # سجل العملية في قاعدة البيانات
            duration = round(time.time() - start_time, 2)
            client = pymongo.MongoClient("mongodb+srv://shaimaaahmad135:CmCkK7iAUH1lVPCd@cluster0.lb4ve1f.mongodb.net/erasingTools?retryWrites=true&w=majority")
            db = client["erasingTools"]
            history_col = db["History"]
            history_col.insert_one({
                "email": email,
                "action": "erase",
                "file_amount": 1,
                "duration": f"{duration} sec",
                "date": datetime.now().strftime("%Y-%m-%d"),
                "time": datetime.now().strftime("%H:%M:%S"),
                "notes": "تم المسح الآمن لملف"
            })

            return JsonResponse({"message": f"تم مسح الملف نهائيًا بعد {passes} مرات كتابة: {path}"})

        elif os.path.isdir(path):
            file_count = 0
            for root, dirs, files in os.walk(path, topdown=False):
                for name in files:
                    file_path = os.path.join(root, name)
                    overwrite_file(file_path, passes)
                    os.remove(file_path)
                    file_count += 1
                for name in dirs:
                    os.rmdir(os.path.join(root, name))
            os.rmdir(path)

            duration = round(time.time() - start_time, 2)
            client = pymongo.MongoClient("mongodb+srv://shaimaaahmad135:CmCkK7iAUH1lVPCd@cluster0.lb4ve1f.mongodb.net/erasingTools?retryWrites=true&w=majority")
            db = client["erasingTools"]
            history_col = db["History"]
            history_col.insert_one({
                "email": email,
                "action": "erase",
                "file_amount": file_count,
                "duration": f"{duration} sec",
                "date": datetime.now().strftime("%Y-%m-%d"),
                "time": datetime.now().strftime("%H:%M:%S"),
                "notes": "تم المسح الآمن لمجلد"
            })

            return JsonResponse({"message": f"تم مسح المجلد نهائيًا بعد {passes} مرات كتابة: {path}"})

        else:
            return JsonResponse({"error": "المسار ليس ملف أو مجلد صالح."}, status=400)

    except Exception as e:
        return JsonResponse({"error": f"خطأ أثناء المسح النهائي: {e}"}, status=500)
def recover_files_view2(request):
    e01_path = request.GET.get('e01_path')
    notes = request.GET.get('notes', '')
    method = request.GET.get('method', 'deep')

    if not e01_path or not os.path.exists(e01_path):
        return JsonResponse({"error": "يرجى إدخال مسار صالح لملف E01"}, status=400)

    try:
        filename = os.path.splitext(os.path.basename(e01_path))[0]
        downloads = os.path.join(os.path.expanduser("~"), "Downloads")
        raw_path = os.path.join(downloads, f"{filename}.raw")
        recovered_folder = os.path.join(downloads, f"{filename}_recovered")
        os.makedirs(recovered_folder, exist_ok=True)

        # ✅ تحويل E01 إلى RAW باستخدام pyewf فقط
        filenames = pyewf.glob(e01_path)
        ewf_handle = pyewf.handle()
        ewf_handle.open(filenames)

        with open(raw_path, "wb") as raw_file:
            buffer_size = 1024 * 1024  # 1MB
            media_size = ewf_handle.get_media_size()
            offset = 0
            while offset < media_size:
                read_size = min(buffer_size, media_size - offset)
                ewf_handle.seek(offset)
                data = ewf_handle.read(read_size)
                raw_file.write(data)
                offset += read_size

        ewf_handle.close()

        # ✅ تشغيل photorec على ملف RAW
        photorec_cmd = [
            "C:\\tools\\testdisk-7.3-WIP\\photorec_win.exe",
            "/d", recovered_folder,
            "/cmd", raw_path,
            "options,search"
        ]
        run = subprocess.run(photorec_cmd, capture_output=True, text=True)
        if run.returncode != 0:
            return JsonResponse({"error": "فشل استرجاع الملفات", "details": run.stderr}, status=500)

        return JsonResponse({
            "message": "✅ تم استرجاع الملفات بنجاح!",
            "output_folder": os.path.basename(recovered_folder),
            "note": "الملفات موجودة داخل مجلد التنزيلات"
        })

    except Exception as e:
        return JsonResponse({"error": f"حدث خطأ أثناء الاسترجاع: {str(e)}"}, status=500)
def recover_files_view(request):
    e01_path = request.GET.get('e01_path')
    notes = request.GET.get('notes', '')
    method = request.GET.get('method', 'deep')
    email = request.session.get('fav')  # لازم يكون المستخدم مسجل دخول

    if not e01_path or not os.path.exists(e01_path):
        return JsonResponse({"error": "يرجى إدخال مسار صالح لملف E01"}, status=400)

    try:
        start_time = time.time()

        filename = os.path.splitext(os.path.basename(e01_path))[0]
        downloads = os.path.join(os.path.expanduser("~"), "Downloads")
        raw_path = os.path.join(downloads, f"{filename}.raw")
        recovered_folder = os.path.join(downloads, f"{filename}_recovered")
        os.makedirs(recovered_folder, exist_ok=True)

        # ✅ تحويل E01 إلى RAW باستخدام pyewf فقط
        filenames = pyewf.glob(e01_path)
        ewf_handle = pyewf.handle()
        ewf_handle.open(filenames)

        with open(raw_path, "wb") as raw_file:
            buffer_size = 1024 * 1024  # 1MB
            media_size = ewf_handle.get_media_size()
            offset = 0
            while offset < media_size:
                read_size = min(buffer_size, media_size - offset)
                ewf_handle.seek(offset)
                data = ewf_handle.read(read_size)
                raw_file.write(data)
                offset += read_size

        ewf_handle.close()

        # ✅ تشغيل photorec على ملف RAW
        photorec_cmd = [
            "C:\\tools\\testdisk-7.3-WIP\\photorec_win.exe",
            "/d", recovered_folder,
            "/cmd", raw_path,
            "options,search"
        ]
        run = subprocess.run(photorec_cmd, capture_output=True, text=True)
        if run.returncode != 0:
            return JsonResponse({"error": "فشل استرجاع الملفات", "details": run.stderr}, status=500)

        duration = round(time.time() - start_time, 2)

        # ✅ تسجيل في history
        client = pymongo.MongoClient("mongodb+srv://shaimaaahmad135:CmCkK7iAUH1lVPCd@cluster0.lb4ve1f.mongodb.net/erasingTools?retryWrites=true&w=majority")
        db = client["erasingTools"]
        history_col = db["History"]

        history_col.insert_one({
            "email": email,
            "action": "recovery",
            "file_amount": "multiple",
            "duration": f"{duration} sec",
            "method": method,
            "recovery_mode": "pyewf + photorec",
            "date": datetime.now().strftime("%Y-%m-%d"),
            "time": datetime.now().strftime("%H:%M:%S"),
            "notes": notes or "استرجاع من ملف E01"
        })

        return JsonResponse({
            "message": "✅ تم استرجاع الملفات بنجاح!",
            "output_folder": os.path.basename(recovered_folder),
            "note": "الملفات موجودة داخل مجلد التنزيلات"
        })

    except Exception as e:
        return JsonResponse({"error": f"حدث خطأ أثناء الاسترجاع: {str(e)}"}, status=500)
@csrf_exempt
def Logout(request):
    request.session['fav'] = "" # to clear data even if flush failed
    request.session.flush()
    return redirect("http://127.0.0.1:8000/")