import random
import datetime
from django.utils import timezone
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from patients.models import Patient, MedicalRecord

class Command(BaseCommand):
    help = 'Заполняет базу данных высококачественными тестовыми медицинскими данными (Узбекистан, латиница)'

    def handle(self, *args, **kwargs):
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@cdss.local', 'admin')
            self.stdout.write(self.style.SUCCESS('Суперпользователь admin/admin успешно создан!'))

        # Очищаем старые данные
        Patient.objects.all().delete()
        self.stdout.write(self.style.WARNING('Старые записи пациентов удалены.'))

        patients_info = [
            {"full_name": "Rustamov Alisher Temurovich", "birth_date": "1980-05-15", "gender": "Мужской", "iin": "800515300123"},
            {"full_name": "Karimova Nargiza Davronovna", "birth_date": "1952-11-20", "gender": "Женский", "iin": "521120400456"},
            {"full_name": "Abdullaev Bekzod Shuxratovich", "birth_date": "1975-03-10", "gender": "Мужской", "iin": "750310300789"},
            {"full_name": "Yusupova Malika Rahmatovna", "birth_date": "1968-08-05", "gender": "Женский", "iin": "680805400321"},
        ]

        # Детально проработанные визиты (хронология от старого к новому)
        # Пациент 1: Пневмония (от тяжелого состояния к выздоровлению)
        p1_visits = [
            {
                "chief_complaint": "Tana haroratining 39.5°C gacha keskin ko'tarilishi, qattiq qaltirash, quruq va azobli yo'tal, o'ng ko'krak qafasida chuqur nafas olganda sanchuvchi og'riq. Keskin holsizlik, ishtahasizlik.",
                "anamnesis": "Anamnesis morbi: Kasallik 3 kun oldin qattiq sovuq qotishdan so'ng boshlangan. Dastlab subfebril harorat va burun bitishi kuzatilgan. Kecha kechqurun harorat 39°C dan oshgan. Uy sharoitida Paratsetamol ichgan, samarasi qisqa muddatli (2 soat). \nAnamnesis vitae: Ilgari o'pka kasalliklari bilan og'rimagan. Chekmaydi.",
                "diagnoses": ["J18.9 Kasalxonadan tashqari pnevmoniya, o'ng o'pka quyi bo'lagi, o'rta og'ir kechishi", "J06.9 O'tkir respirator infeksiya"],
                "medications": ["Azitromitsin 500mg - 1 mahal/kun", "Ambroksol 30mg - 3 mahal/kun", "Ibuprofen 400mg (harorat >38.5°C bo'lganda)", "Ko'p miqdorda suyuqlik ichish"],
                "lab_results": {"UAK": "Leykotsitlar: 15.2 x10^9/L (N: 4-9), EChT (SOE): 42 mm/soat, Tayoqchasimon neytrofillar: 12%", "Rentgenografiya": "O'ng o'pkaning S8-S9 segmentlarida infiltrativ o'zgarishlar, o'pka rasmi kuchaygan."},
                "vitals": {"Harorat": "39.2", "Puls": "105", "Qon bosimi (A/D)": "110/70", "SpO2": "92"},
                "allergies": "Penitsillin (eshak yemi)"
            },
            {
                "chief_complaint": "Haroratning 37.5°C gacha pasayishi, yo'talning nam (balg'amli) xarakterga o'tishi. Yashil-sariq rangli balg'am ajralishi. Holsizlik saqlanib qolgan, ammo ishtaha biroz yaxshilangan.",
                "anamnesis": "Antibakterial terapiya (Azitromitsin) boshlanganiga 4 kun bo'ldi. Bemorda ijobiy dinamika kuzatilmoqda: tunda harorat ko'tarilishi to'xtagan, ko'krakdagi og'riq kamaygan.",
                "diagnoses": ["J18.9 Kasalxonadan tashqari pnevmoniya (ijobiy dinamika bilan)"],
                "medications": ["Azitromitsin 500mg - yana 2 kun davom ettirish", "Ambroksol - balg'am ko'chishini osonlashtirish uchun", "Vitamin terapiya (Neyromultivit)"],
                "lab_results": {"UAK (dinamikada)": "Leykotsitlar: 9.5 x10^9/L (pasayish), EChT: 28 mm/soat", "SpO2 tahlili": "Oksigenatsiya yaxshilangan, nafas yetishmovchiligi belgilari yo'q."},
                "vitals": {"Harorat": "37.2", "Puls": "85", "Qon bosimi (A/D)": "115/75", "SpO2": "96"},
                "allergies": "Penitsillin (eshak yemi)"
            },
            {
                "chief_complaint": "Vaqti-vaqti bilan quruq yo'tal (ayniqsa ertalab). Harorat normal. Holsizlik deyarli yo'q.",
                "anamnesis": "Antibiotik kursi to'liq tugatilgan. Bemor o'zini yaxshi his qilmoqda, ishga chiqishga tayyor. Kechasi yo'tal bezovta qilmaydi.",
                "diagnoses": ["J18.9 Kasalxonadan tashqari pnevmoniya - Rekonvalessensiya (Sog'ayish) davri"],
                "medications": ["Dori-darmonlar bekor qilingan", "Nafas gimnastikasi", "Ochiq havoda sayr qilish"],
                "lab_results": {"UAK": "Barcha ko'rsatkichlar me'yorida (Leykotsitlar 6.2, EChT 12)", "Rentgen nazorati": "Infiltratsiya so'rilgan, o'pka maydoni toza."},
                "vitals": {"Harorat": "36.6", "Puls": "72", "Qon bosimi (A/D)": "120/80", "SpO2": "99"},
                "allergies": "Penitsillin (eshak yemi)"
            }
        ]

        # Пациент 2: Гипертония + Стенокардия (хроника, постепенное ухудшение, затем стабилизация)
        p2_visits = [
            {
                "chief_complaint": "Boshning ensa qismida og'irlik hissi, ko'z oldida miltirashlar. Tez charchash, quloqlarda shovqin.",
                "anamnesis": "Gipertoniya kasalligi 10 yildan beri. Doimiy dori qabul qilmaydi (faqat bosim ko'tarilganda Enalapril ichadi). Oxirgi 2 oyda stresslar fonida arterial bosim tez-tez 160/100 gacha ko'tarilmoqda.",
                "diagnoses": ["I11.9 Gipertoniya kasalligi, II bosqich, xavf 3 (Yuqori)"],
                "medications": ["Lizinopril 10mg - ertalab", "Amlodipin 5mg - kechqurun", "Tuz va suyuqlikni cheklash (parhez)"],
                "lab_results": {"Biokimyo": "Xolesterin: 6.8 mmol/L (yuqori), Kreatinin: 110 µmol/L", "EKG": "Chap qorincha gipertrofiyasi belgilari (Sokolov-Layon indeksi >35mm). Sinus ritmi."},
                "vitals": {"Harorat": "36.5", "Puls": "88", "Qon bosimi (A/D)": "165/100", "SpO2": "97"},
                "allergies": "Yo'q"
            },
            {
                "chief_complaint": "Yurak sohasida siquvchi og'riq, jismoniy harakatda (zinalardan ko'tarilganda) paydo bo'ladi. Nafas qisishi. Bosh og'rig'i biroz kamaygan.",
                "anamnesis": "Qon bosimi dorilarini qabul qilish fonida barqarorlashgan (135/85 atrofida). Biroq, oxirgi haftada ko'krak qafasida stenokardik xurujlar boshlangan. Xuruj tinch holatda yoki Nitroglitserin shimib olingach 3-5 daqiqada o'tib ketadi.",
                "diagnoses": ["I20.8 Zo'riqish stenokardiyasi, II FK", "I11.9 Gipertoniya kasalligi"],
                "medications": ["Bisoprolol 5mg (yurak urishini sekinlashtirish uchun)", "Aspirin Kardio 100mg", "Rosuvastatin 20mg", "Nitroglitserin sprey (xuruj vaqtida)"],
                "lab_results": {"ExoKG (Yurak UZIda)": "Chap qorincha gipertrofiyasi. Haydash fraksiyasi (EF): 55%. Qopqoqlar butun.", "Koagulogramma": "TLPZ (PNJP) - 4.5 mmol/L (Juda yuqori)."},
                "vitals": {"Harorat": "36.6", "Puls": "76", "Qon bosimi (A/D)": "140/90", "SpO2": "96"},
                "allergies": "Yo'q"
            },
            {
                "chief_complaint": "Ahvoli qoniqarli. Ko'krak qafasidagi og'riqlar faqat kuchli jismoniy zo'riqishda paydo bo'ladi. Bosh og'rimaydi.",
                "anamnesis": "Bemorda statinlar va betablokatorlar terapiyasi fonida ahvol sezilarli yaxshilangan. Dori-darmonlarni muntazam qabul qilmoqda. Parhezga rioya qiladi.",
                "diagnoses": ["I20.8 Zo'riqish stenokardiyasi, II FK (Barqaror holat)", "I11.9 Gipertoniya kasalligi - maqsadli bosimga erishildi"],
                "medications": ["Bisoprolol 5mg", "Rosuvastatin 20mg", "Lizinopril 10mg"],
                "lab_results": {"Lipidogramma (Dinamika)": "Umumiy xolesterin: 5.2 mmol/L, TLPZ: 3.0 mmol/L (sezilarli pasayish)."},
                "vitals": {"Harorat": "36.5", "Puls": "68", "Qon bosimi (A/D)": "125/80", "SpO2": "98"},
                "allergies": "Yo'q"
            }
        ]

        # Пациент 3: Гастрит / Язва
        p3_visits = [
            {
                "chief_complaint": "Epigastral sohada ovqatlanishdan 1-1.5 soat o'tib boshlanadigan simillovchi og'riq. Kuchli zarda bo'lishi, tez-tez nordon va havo bilan kekirish. Ba'zida ko'ngil aynishi.",
                "anamnesis": "So'nggi 2 oydan beri oshqozon sohasida noqulayliklar bezovta qiladi. Ishida stress ko'p, tushlikka odatda quruq ovqat yoki fast-fud iste'mol qiladi. Ko'p miqdorda qora qahva ichadi.",
                "diagnoses": ["K21.0 Gastroezofageal reflyuks kasalligi (GERD)", "K29.3 Surunkali gastrit (tekshiruv talab qilinadi)"],
                "medications": ["FGDZ tekshiruviga yo'llanma", "Antatsidlar (Almagel) simptomatik", "Spazmolitik (No-shpa) og'riq bo'lganda"],
                "lab_results": {"Fekal okkult qon testi (Yashirin qon)": "Manfiy"},
                "vitals": {"Harorat": "36.8", "Puls": "75", "Qon bosimi (A/D)": "115/75", "SpO2": "99"},
                "allergies": "Novokain"
            },
            {
                "chief_complaint": "Og'riqlar xarakteri saqlanib qolgan, ayniqsa tunda och qoringa og'riq kuchayadi. Ovqat yegandan so'ng og'riq biroz pasayadi.",
                "anamnesis": "FGDZ natijalari olingan. Shilliq qavatda yarali nuqsonlar aniqlangan. Bemor kechasi bilan uxlay olmaganini aytadi.",
                "diagnoses": ["K26.3 O'n ikki barmoqli ichak yarasi, o'tkir bosqich", "H.pylori assotsiatsiyalangan"],
                "medications": ["Eradikatsiya terapiyasi (1-liniya):", "Omeprazol 20mg x 2 mahal", "Klaritromitsin 500mg x 2 mahal", "Amoksitsillin 1000mg x 2 mahal (14 kun)"],
                "lab_results": {
                    "FGDZ (Endoskopiya)": "O'n ikki barmoqli ichak piyozchasida o'lchami 0.8x0.6 sm bo'lgan, qirralari giperemiyalangan yara (Yazva). Atrofi kuchli yallig'langan.",
                    "Ureaz testi (H.pylori)": "Keskin Ijobiy (+++)"
                },
                "vitals": {"Harorat": "37.0", "Puls": "82", "Qon bosimi (A/D)": "120/80", "SpO2": "98"},
                "allergies": "Novokain"
            },
            {
                "chief_complaint": "Shikoyatlar yo'q. Zarda bo'lishi va tunda og'riqlar to'liq o'tib ketgan. Ishtaha yaxshi.",
                "anamnesis": "Eradikatsiya kursi (14 kun) to'liq tugatilgan. Bemor parhezga (Stol №1) qat'iy rioya qilgan. Dorilarning nojo'ya ta'siri (diareya) kuzatilgan, ammo probiotiklar yordamida bartaraf etilgan.",
                "diagnoses": ["K26.7 O'n ikki barmoqli ichak yarasi (chandiqlanish bosqichi)"],
                "medications": ["Antibiotiklar to'xtatildi", "Omeprazol 20mg (ertalab) yana 2 hafta", "Qat'iy parhez (Stol №1)"],
                "lab_results": {"Nazorat FGDZ": "Yara o'rnida qizil chandiq hosil bo'lgan (Pushti chandiq bosqichi). H.pylori nafas testi - Manfiy (-)."},
                "vitals": {"Harorat": "36.6", "Puls": "70", "Qon bosimi (A/D)": "115/75", "SpO2": "99"},
                "allergies": "Novokain"
            }
        ]

        # Пациент 4: Сахарный диабет 2 типа (первичное выявление -> корректировка -> стабилизация)
        p4_visits = [
            {
                "chief_complaint": "Doimiy chanqash (polidipsiya), kuniga 4-5 litrgacha suv ichish. Tez-tez hojatga chiqish (ayniqsa kechasi). Terining kuchli qichishishi, so'nggi 3 oy ichida sababsiz 8 kg vazn yo'qotish. Tez charchash.",
                "anamnesis": "Ilgari qonidagi qand miqdorini o'lchamagan. Onasi qandli diabet bilan kasallangan. Kasbiga ko'ra hisobchi, harakati kam. Oxirgi yarim yilda asabiy stresslar fonida shirinlikka ruju qo'ygan.",
                "diagnoses": ["E11.9 Qandli diabet 2-tur, birinchi marta aniqlangan, dekompensatsiya bosqichi"],
                "medications": ["Metformin 500mg - kechqurun", "Qat'iy diabetik parhez (Stol №9)", "Jismoniy faollikni oshirish"],
                "lab_results": {
                    "Qon biokimyosi": "Glyukoza (och qoringa) - 15.4 mmol/L, Glikirlangan gemoglobin (HbA1c) - 10.2% (Norma < 6.0)",
                    "UAM (Peshob tahlili)": "Solishtirma og'irlik - 1030, Glyukozuriya (peshobda qand) - 3.0%, Keton tanachalari - (+) ijobiy"
                },
                "vitals": {"Harorat": "36.6", "Puls": "88", "Qon bosimi (A/D)": "140/90", "SpO2": "98"},
                "allergies": "Yo'q"
            },
            {
                "chief_complaint": "Chanqash hissi biroz kamaygan, lekin hali ham bezovta qiladi. Tunda peshobga chiqish 1-2 martagacha qisqargan. Qichishish kamaygan. Oyoq kaftlarida uvishish (sanchish) hissi paydo bo'lgan.",
                "anamnesis": "Metformin va parhez fonida och qoringa qand miqdori 9-10 mmol/L gacha pasaygan. Ammo ovqatdan so'ng ko'rsatkichlar baribir yuqoriligicha qolmoqda. Nevrolog ko'rigidan o'tdi - diabetik polineyropatiya belgilari aniqlandi.",
                "diagnoses": ["E11.4 Qandli diabet 2-tur, subkompensatsiya. Diabetik distal polineyropatiya, sensor formasi"],
                "medications": ["Metformin dozasi oshirildi: 1000mg x 2 mahal", "Gliklazid (Diabeton MR) 30mg - ertalab", "Tiokt kislotasi (Tiogamma) 600mg - asab tolalarini himoyalash uchun"],
                "lab_results": {
                    "Qon glyukozasi profili": "Och qoringa: 9.2 mmol/L. Ovqatdan 2 soat o'tib: 13.5 mmol/L.",
                    "Lipidogramma": "Triglitseridlar - 3.2 mmol/L (yuqori)"
                },
                "vitals": {"Harorat": "36.4", "Puls": "80", "Qon bosimi (A/D)": "135/85", "SpO2": "98"},
                "allergies": "Yo'q"
            },
            {
                "chief_complaint": "Umumiy ahvoli qoniqarli. Chanqash, qichishish yo'q. Vazn barqarorlashgan. Oyoqlardagi uvishishlar faqat kechasi biroz seziladi.",
                "anamnesis": "Kombinatsiyalangan terapiya yordamida qand miqdori maqsadli ko'rsatkichlarga tushgan. Uyda glyukometr bilan o'lchaganda och qoringa 6.5-7.0, to'q qoringa 8.0-9.0 gacha chiqyapti.",
                "diagnoses": ["E11.4 Qandli diabet 2-tur, kompensatsiya bosqichi. Diabetik neyropatiya"],
                "medications": ["Metformin 1000mg x 2 mahal", "Gliklazid 30mg", "Doimiy monitoring"],
                "lab_results": {
                    "Glikirlangan gemoglobin (HbA1c)": "7.1% (Yaxshi dinamika, pasayish)",
                    "Buyrak probalari": "Kreatinin - 85 µmol/L, Siydikchil (Mochevina) - 5.5 mmol/L (Me'yor)"
                },
                "vitals": {"Harorat": "36.6", "Puls": "74", "Qon bosimi (A/D)": "130/80", "SpO2": "99"},
                "allergies": "Yo'q"
            }
        ]

        patient_case_map = [p1_visits, p2_visits, p3_visits, p4_visits]

        now = timezone.now()

        for i, p_data in enumerate(patients_info):
            patient, created = Patient.objects.get_or_create(
                iin=p_data['iin'],
                defaults=p_data
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'Yaratildi (Создан): {patient.full_name}'))

            visits = patient_case_map[i]
            num_visits = len(visits)
            
            # Генерируем визиты с отставанием в месяцах (например, визит 1 был полгода назад)
            for v_idx, case in enumerate(visits):
                months_ago = (num_visits - v_idx - 1) * random.randint(1, 2)
                days_ago = months_ago * 30 + random.randint(1, 15)
                visit_date = now - datetime.timedelta(days=days_ago)

                # Добавляем в витальные показатели "Harorat" градусы, если они просто число
                temp_val = case["vitals"]["Harorat"]
                pulse_val = case["vitals"]["Puls"]
                bp_val = case["vitals"]["Qon bosimi (A/D)"]
                spo2_val = case["vitals"]["SpO2"]

                vitals_formatted = {
                    "Harorat": f"{temp_val} °C",
                    "Puls": f"{pulse_val} ud/min",
                    "Qon bosimi (A/D)": bp_val,
                    "SpO2": f"{spo2_val}%"
                }

                record = MedicalRecord.objects.create(
                    patient=patient,
                    chief_complaint=case["chief_complaint"],
                    anamnesis=case["anamnesis"],
                    diagnoses=case["diagnoses"],
                    medications=case["medications"],
                    lab_results=case["lab_results"],
                    vitals=vitals_formatted,
                    allergies=case["allergies"],
                    notes=f"Yozuv ID: {v_idx+1}. Klinikaning elektron bazasiga kiritildi."
                )
                
                # Обновляем дату вручную
                record.created_at = visit_date
                record.save(update_fields=['created_at'])
                
            self.stdout.write(f'  -> {num_visits} ta batafsil vizit qo\'shildi (Добавлена хронология)')

        self.stdout.write(self.style.SUCCESS('--- Yuqori sifatli data generatsiya qilindi! (База успешно заполнена сложными данными) ---'))