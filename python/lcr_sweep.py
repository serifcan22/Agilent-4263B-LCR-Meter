import pyvisa
import time
import re

# --- KULLANICI AYARLARI ---
LCR_ADDRESS = 'GPIB0::17::INSTR'

# Ölçüm Modu Seçimi:
# 'LS' = Seri Endüktans (Standart bobinlerin %90'ı için bu kullanılır)
# 'LP' = Paralel Endüktans (Çok yüksek değerli, demir çekirdekli bobinler için)
SECILEN_MOD = 'LS'

# Taranacak Frekanslar Listesi
FREKANSLAR = [100, 120, 1000, 10000, 100000]


def main():
    rm = pyvisa.ResourceManager()

    try:
        lcr = rm.open_resource(LCR_ADDRESS, read_termination='\n')
        lcr.timeout = 30000  # Tarama için uzun süre

        # 1. CİHAZI HAZIRLA
        print(f"Cihaz hazırlanıyor... (Bobin Modu: {SECILEN_MOD})")
        lcr.clear()
        lcr.write('*RST;*CLS')
        time.sleep(2.0)

        lcr.write(':LEV:VOLT 1')  # 1 Volt Test Sinyali
        lcr.write(':FORM:DATA ASC')  # ASCII Format
        lcr.write(':TRIG:SOUR INT')  # Otomatik Tetik
        lcr.write(':INIT:CONT ON')  # Sürekli Ölçüm

        print(f"\n--- FREKANS TARAMASI BAŞLIYOR ---")
        print(f"Hedef Frekanslar: {FREKANSLAR} Hz\n")

        # --- FREKANS DÖNGÜSÜ ---
        for freq in FREKANSLAR:
            print(f"==========================================")
            print(f" FREKANS: {freq} Hz AYARLANIYOR...")
            print(f"==========================================")

            # Frekansı Ayarla
            lcr.write(f':SOUR:FREQ {freq}')
            time.sleep(0.8)  # Frekans oturması için bekle

            # =======================================================
            # 1. ADIM: ENDÜKTANS (L) ve KALİTE (Q)
            # =======================================================
            # Seçilen moda (LS veya LP) göre ayar yap
            if SECILEN_MOD == 'LS':
                # Seri Mod (FIMP) -> Seri Endüktans
                set_function(lcr, 'FIMP')
                change_screen(lcr, "LS", "Q")
                etiket = "Seri Endüktans (Ls)"

            else:  # LP
                # Paralel Mod (FADM) -> Paralel Endüktans
                set_function(lcr, 'FADM')
                change_screen(lcr, "LP", "Q")
                etiket = "Paralel Endüktans(Lp)"

            val = read_safe(lcr)
            print(f"  [1] {etiket:<21} : {val['val1']:.6e} H")
            print(f"      Kalite (Q)            : {val['val2']:.4f}")

            # =======================================================
            # 2. ADIM: DİRENÇ (R/ESR) ve REAKTANS (X)
            # =======================================================
            # Direnç ölçümü için daima Seri Moda (FIMP) geçiyoruz.
            # Bobinin tel direnci (DC Resistance) seri kabul edilir.
            set_function(lcr, 'FIMP')
            change_screen(lcr, "REAL", "IMAG")  # 'REAL'=R, 'IMAG'=X

            val = read_safe(lcr)
            print(f"  [2] Direnç (R/ESR)        : {val['val1']:.6f} Ohm")
            print(f"      Reaktans (X)          : {val['val2']:.6f} Ohm")

            # =======================================================
            # 3. ADIM: EMPEDANS (Z) ve AÇI (Theta)
            # =======================================================
            # Zaten FIMP (Seri) moddayız
            change_screen(lcr, "MLIN", "PHAS")  # 'MLIN'=Z, 'PHAS'=Açı

            val = read_safe(lcr)
            print(f"  [3] Empedans (Z)          : {val['val1']:.6f} Ohm")
            print(f"      Açı (Theta)           : {val['val2']:.2f} Derece")

            print(" ")  # Boşluk
            time.sleep(0.5)

    except Exception as e:
        print(f"\nHATA OLUŞTU: {e}")
        if 'lcr' in locals():
            print(f"Sistem Hatası: {lcr.query(':SYST:ERR?')}")

    finally:
        if 'lcr' in locals():
            lcr.write(':SYST:LOC')
            lcr.close()
        rm.close()
        print("\nTarama tamamlandı. Bağlantı kapatıldı.")


# --- YARDIMCI FONKSİYONLAR ---

def set_function(device, func_name):
    """Cihazın matematik modunu (Seri/Paralel) ayarlar."""
    try:
        current = device.query(':SENS:FUNC?').strip().replace('"', '').replace("'", "")
        if current != func_name:
            device.write(f":SENS:FUNC '{func_name}'")
            # Ls'den Lp'ye geçerken (FIMP->FADM) işlemci yorulur, bekleme uzun olmalı
            time.sleep(1.0)
    except:
        device.write(f":SENS:FUNC '{func_name}'")
        time.sleep(1.0)


def change_screen(device, param1, param2):
    """Ekrandaki ölçüm parametrelerini değiştirir."""
    try:
        # Önce 2. parametreyi değiştir (Çakışma önleyici)
        device.write(f":CALC2:FORM {param2}")
        time.sleep(0.1)
        # Sonra 1. parametreyi değiştir
        device.write(f":CALC1:FORM {param1}")
        time.sleep(0.8)  # Röle sesi ve ölçüm için bekleme
    except Exception as e:
        print(f"Parametre hatası: {e}")


def read_safe(device):
    """Veriyi okur ve temizler."""
    try:
        raw = device.query(':FETC?')
        nums = re.findall(r'[+-]?\d+\.?\d*E?[+-]?\d*', raw)
        nums = [float(n) for n in nums if n]

        v1, v2 = 0.0, 0.0
        if len(nums) >= 2:
            # İlk sayı statüs kodu mu kontrol et
            if abs(nums[0]) < 10 and nums[0].is_integer():
                v1 = nums[1]
                v2 = nums[2] if len(nums) > 2 else 0.0
            else:
                v1 = nums[0]
                v2 = nums[1]
        return {'val1': v1, 'val2': v2}
    except:
        return {'val1': 0.0, 'val2': 0.0}


if __name__ == "__main__":
    main()


