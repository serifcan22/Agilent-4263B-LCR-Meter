import sys
import time
import random  # Rastgele sayı üretmek için (Demo modu)
from pathlib import Path
from PyQt5 import QtWidgets, uic, QtCore


class OlcumWorker(QtCore.QThread):
    veri_sinyali = QtCore.pyqtSignal(str)

    def __init__(self, secilen_mod, secilen_freq, secilen_volt):
        super().__init__()
        self.mod = secilen_mod
        self.freq = secilen_freq
        self.volt = secilen_volt
        self.calisiyor = True

    def run(self):

        try:
            # Seçilen ayarları göster
            self.veri_sinyali.emit(f">>> {self.mod} | {self.freq} Hz | {self.volt:.2f} V")

            self.veri_sinyali.emit("DEMO • Sanal veri üretiliyor.")
            # --- ÖLÇÜM DÖNGÜSÜ ---
            while self.calisiyor:

                # SAHTE VERİ ÜRET (Demo)
                if 'C' in self.mod:
                    val1 = random.uniform(1.0e-9, 9.0e-6)  # Kapasite benzeri
                    val2 = random.uniform(0.001, 0.05)  # D faktörü
                    p2_name = 'D'
                else:
                    val1 = random.uniform(1.0e-3, 50.0e-3)  # Bobin benzeri
                    val2 = random.uniform(10, 100)  # Q faktörü
                    p2_name = 'Q'

                time.sleep(0.5)  # Cihaz gecikmesi taklidi

                if not self.calisiyor:
                    break
                self.veri_sinyali.emit(f"Mod: {self.mod} | Değer: {val1:.6e} | {p2_name}: {val2:.4f}")

                # Ek simülasyon verileri
                if random.random() > 0.7:
                    self.veri_sinyali.emit(
                        f"   -> R: {random.uniform(1, 10):.4f} Ohm | Z: {random.uniform(10, 100):.4f} Ohm")

        except Exception as e:
            self.veri_sinyali.emit(f"HATA: {e}")

    def durdur(self):
        self.calisiyor = False


# --- ARAYÜZ ---
class AnaUygulama(QtWidgets.QWidget):
    def __init__(self):
        super(AnaUygulama, self).__init__()

        # Tasarımı Yükle
        try:
            uic.loadUi(str(Path(__file__).with_name('tasarim.ui')), self)
        except FileNotFoundError:
            QtWidgets.QMessageBox.critical(self, "Hata",
                                           "'tasarim.ui' dosyası bulunamadı!\nLütfen Python dosyasıyla yan yana koyun.")
            sys.exit()

        self.setWindowTitle("Agilent 4263B • LCR Demo")
        self.dsb_volt.setDecimals(2)
        self.dsb_volt.setRange(0.02, 1.00)
        self.dsb_volt.setValue(1.00)
        self.dsb_volt.setSingleStep(0.1)
        self.worker = None

        self.btn_baslat.clicked.connect(self.baslat_tiklandi)
        self.btn_durdur.clicked.connect(self.durdur_tiklandi)
        self.btn_durdur.setEnabled(False)

        mode_text = "DEMO"
        self.txt_log.setPlainText(f"Sistem Hazır [{mode_text}].\nAyarları seçip BAŞLAT diyebilirsin.")

    def baslat_tiklandi(self):
        secilen_mod = self.cmb_mod.currentText()
        secilen_freq = self.comboBox.currentText()
        secilen_volt = self.dsb_volt.value()

        self.btn_baslat.setEnabled(False)
        self.btn_durdur.setEnabled(True)
        self.txt_log.clear()

        self.worker = OlcumWorker(secilen_mod, secilen_freq, secilen_volt)
        self.worker.veri_sinyali.connect(self.log_yaz)
        self.worker.finished.connect(self.islem_bitti)
        self.worker.start()

    def durdur_tiklandi(self):
        self.txt_log.append("Durduruluyor...")
        if self.worker is not None:
            self.worker.durdur()

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.durdur()
            self.worker.wait()
        event.accept()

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
