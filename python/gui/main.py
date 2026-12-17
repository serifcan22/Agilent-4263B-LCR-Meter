import sys
import time
import random  # Rastgele sayı üretmek için (Demo modu)
import pyvisa
from PyQt5 import QtWidgets, uic, QtCore

# --- AYARLAR ---
# Evdeysen veya cihaz bağlı değilse burayı True yap
DEMO_MODU = True

LCR_ADDRESS = 'GPIB0::17::INSTR'


class OlcumWorker(QtCore.QThread):
    veri_sinyali = QtCore.pyqtSignal(str)
    bitti_sinyali = QtCore.pyqtSignal()

    def __init__(self, secilen_mod, secilen_freq, secilen_volt):
        super().__init__()
        self.mod = secilen_mod
        self.freq = secilen_freq
        self.volt = secilen_volt
        self.calisiyor = True

    def run(self):
        rm = pyvisa.ResourceManager()
        lcr = None

        try:
            # --- BAĞLANTI SİMÜLASYONU ---
            self.veri_sinyali.emit(f">>> CİHAZA BAĞLANILIYOR... ({self.freq}Hz, {self.volt}V)")

            if not DEMO_MODU:
                # GERÇEK CİHAZ KODLARI (Labdayken burası çalışır)
                lcr = rm.open_resource(LCR_ADDRESS)
                lcr.timeout = 20000
                lcr.clear()
                lcr.write('*RST;*CLS')
                lcr.write(f':SOUR:FREQ {self.freq}')
                lcr.write(f':LEV:VOLT {self.volt}')
                # Mod ayarları vs... (Kısaltıldı, mantık aynı)
                lcr.write(':INIT:CONT ON')
            else:
                # EV MODU (Demo)
                time.sleep(1.0)  # Bağlanıyormuş gibi bekle
                self.veri_sinyali.emit("(Demo Modu: Sanal veri üretiliyor...)")

            self.veri_sinyali.emit(">>> ÖLÇÜM BAŞLADI")

            # --- ÖLÇÜM DÖNGÜSÜ ---
            while self.calisiyor:

                # VERİ OKUMA KISMI
                if not DEMO_MODU:
                    # Gerçek cihazdan oku
                    # (Buraya önceki kodlardaki okuma/parse işlemleri gelecek)
                    pass
                else:
                    # SAHTE VERİ ÜRET (Demo)
                    # Seçilen moda göre mantıklı sayılar uyduralım
                    if 'C' in self.mod:
                        val1 = random.uniform(1.0e-9, 9.0e-6)  # Kapasite benzeri
                        val2 = random.uniform(0.001, 0.05)  # D faktörü
                        p2_name = 'D'
                    else:
                        val1 = random.uniform(1.0e-3, 50.0e-3)  # Bobin benzeri
                        val2 = random.uniform(10, 100)  # Q faktörü
                        p2_name = 'Q'

                    time.sleep(0.5)  # Cihaz gecikmesi taklidi

                # Ekrana Yazdır
                if DEMO_MODU:
                    self.veri_sinyali.emit(f"Mod: {self.mod} | Değer: {val1:.6e} | {p2_name}: {val2:.4f}")

                    # Ara sıra R ve Z ölçümü de yapmış gibi ekrana basalım
                    if random.random() > 0.7:
                        self.veri_sinyali.emit(
                            f"   -> R: {random.uniform(1, 10):.4f} Ohm | Z: {random.uniform(10, 100):.4f} Ohm")

        except Exception as e:
            self.veri_sinyali.emit(f"HATA: {e}")
        finally:
            if not DEMO_MODU and lcr:
                try:
                    lcr.close()
                except:
                    pass
            rm.close()
            self.bitti_sinyali.emit()

    def durdur(self):
        self.calisiyor = False


# --- ARAYÜZ ---
class AnaUygulama(QtWidgets.QMainWindow):
    def __init__(self):
        super(AnaUygulama, self).__init__()

        # Tasarımı Yükle
        try:
            uic.loadUi('tasarim.ui', self)
        except FileNotFoundError:
            QtWidgets.QMessageBox.critical(self, "Hata",
                                           "'tasarim.ui' dosyası bulunamadı!\nLütfen Python dosyasıyla yan yana koyun.")
            sys.exit()

        # Tasarımda ayarlayamadığın Voltaj kutusunu kodla düzeltelim:
        try:
            self.dsb_volt.setDecimals(2)
            self.dsb_volt.setMinimum(0.02)
            self.dsb_volt.setMaximum(1.00)
            self.dsb_volt.setValue(1.00)
            self.dsb_volt.setSingleStep(0.1)
        except:
            print("Uyarı: dsb_volt bulunamadı, tasarımda ismi doğru mu?")

        self.btn_baslat.clicked.connect(self.baslat_tiklandi)
        self.btn_durdur.clicked.connect(self.durdur_tiklandi)
        self.btn_durdur.setEnabled(False)

        mode_text = "DEMO (EV)" if DEMO_MODU else "GERÇEK CİHAZ"
        self.txt_log.setPlainText(f"Sistem Hazır [{mode_text}].\nAyarları seçip BAŞLAT diyebilirsin.")

    def baslat_tiklandi(self):
        # Arayüzden verileri al
        # try-except koydum ki tasarımda combobox boşsa patlamasın
        try:
            secilen_mod = self.cmb_mod.currentText()
            secilen_freq = self.cmb_freq.currentText()
            secilen_volt = self.dsb_volt.value()
        except:
            secilen_mod = "CS"
            secilen_freq = "1000"
            secilen_volt = 1.0

        self.btn_baslat.setEnabled(False)
        self.btn_durdur.setEnabled(True)
        self.txt_log.clear()

        self.worker = OlcumWorker(secilen_mod, secilen_freq, secilen_volt)
        self.worker.veri_sinyali.connect(self.log_yaz)
        self.worker.bitti_sinyali.connect(self.islem_bitti)
        self.worker.start()

    def durdur_tiklandi(self):
        self.txt_log.append("Durduruluyor...")
        if hasattr(self, 'worker'):
            self.worker.durdur()

    def log_yaz(self, mesaj):
        self.txt_log.append(mesaj)

    def islem_bitti(self):
        self.btn_baslat.setEnabled(True)
        self.btn_durdur.setEnabled(False)
        self.txt_log.append("--- Bitti ---")


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = AnaUygulama()
    window.show()
    sys.exit(app.exec_())