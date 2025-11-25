import sys
import math
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QLabel, QFrame, QMessageBox)
from PySide6.QtCore import QTimer, Qt, QPoint, QRect
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QPixmap

# Yeni sınıf adları ile import yapıyoruz
from oyun_elemanlari import Goblin, Sovalye, Ejderha, TaretKulesi, DondurmaKulesi, SahiKulesi

# --- OYUN AYARLARI VE SABİTLER ---
BASLANGIC_CAN = 100
BASLANGIC_PARA = 200

# Harita Yolu (Koordinatlar: x, y)
YOL_KOORDINATLARI = [
    (0, 100), (150, 100), (150, 300), (400, 300), 
    (400, 100), (650, 100), (650, 400), (800, 400)
]

class OyunAlani(QWidget):
    def __init__(self, ebeveyn=None):
        super().__init__(ebeveyn)
        self.setMouseTracking(True)
        self.ebeveyn = ebeveyn

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # 1. Arka Planı Çiz (Harita Zemin Resmi)
        if self.ebeveyn.gorsel_harita and not self.ebeveyn.gorsel_harita.isNull():
            painter.drawPixmap(self.rect(), self.ebeveyn.gorsel_harita)
        else:
            painter.fillRect(self.rect(), QColor(20, 20, 30))

        # 2. Yolu Çiz (Yol Dokusu ile)
        if self.ebeveyn.gorsel_yol_dokusu and not self.ebeveyn.gorsel_yol_dokusu.isNull():
            yol_fircasi = QBrush(self.ebeveyn.gorsel_yol_dokusu)
            painter.setBrush(yol_fircasi)
        else:
            yol_fircasi = QBrush(QColor(0, 255, 255))
            painter.setBrush(yol_fircasi)

        pen = QPen(yol_fircasi, 40, Qt.SolidLine)
        pen.setJoinStyle(Qt.RoundJoin)
        painter.setPen(pen)
        
        yol_noktalari = [QPoint(x, y) for x, y in YOL_KOORDINATLARI]
        if yol_noktalari:
            for i in range(len(yol_noktalari) - 1):
                painter.drawLine(yol_noktalari[i], yol_noktalari[i+1])

        # 3. Kuleleri Çiz (Görseller ile)
        for kule in self.ebeveyn.kuleler:
            x, y = kule['x'], kule['y']
            
            kule_gorsel = None
            if isinstance(kule['nesne'], TaretKulesi):
                kule_gorsel = self.ebeveyn.gorsel_taret_kule
            elif isinstance(kule['nesne'], DondurmaKulesi):
                kule_gorsel = self.ebeveyn.gorsel_dondurma_kule
            elif isinstance(kule['nesne'], SahiKulesi):
                kule_gorsel = self.ebeveyn.gorsel_sahi_kule

            if kule_gorsel and not kule_gorsel.isNull():
                g_w, g_h = kule_gorsel.width(), kule_gorsel.height()
                hedef_rect = QRect(int(x - g_w / 2), int(y - g_h / 2), g_w, g_h)
                painter.drawPixmap(hedef_rect, kule_gorsel)
        
        # 4. Düşmanları Çiz (Görseller ile)
        for dusman in self.ebeveyn.dusmanlar:
            if not hasattr(dusman, 'x'): continue

            painter.save() 
            
            gorsel_pixmap = None
            if isinstance(dusman, Sovalye):
                gorsel_pixmap = self.ebeveyn.gorsel_sovalye
            elif isinstance(dusman, Ejderha):
                gorsel_pixmap = self.ebeveyn.gorsel_ejderha
            elif isinstance(dusman, Goblin):
                gorsel_pixmap = self.ebeveyn.gorsel_goblin

            if gorsel_pixmap and not gorsel_pixmap.isNull():
                g_w, g_h = gorsel_pixmap.width(), gorsel_pixmap.height()
                hedef_rect = QRect(int(dusman.x - g_w / 2), int(dusman.y - g_h / 2), g_w, g_h)
                painter.drawPixmap(hedef_rect, gorsel_pixmap)

                # --- SAĞLIK BARINI ÇİZ ---
                oran = dusman.can / dusman.max_can
                bar_genislik = 30
                bar_yukseklik = 4
                bar_y = int(dusman.y) - (g_h // 2) - 5
                bar_x = int(dusman.x) - bar_genislik // 2
                
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(QColor(255, 0, 0))) # Kırmızı (Toplam Can)
                painter.drawRect(bar_x, bar_y, bar_genislik, bar_yukseklik)
                
                painter.setBrush(QBrush(QColor(0, 255, 0))) # Yeşil (Mevcut Can)
                painter.drawRect(bar_x, bar_y, int(bar_genislik * oran), bar_yukseklik)
            
            painter.restore()

class AnaPencere(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Fantastik Kule Savunması")
        self.setGeometry(100, 100, 900, 600)
        
        self.can = BASLANGIC_CAN
        self.para = BASLANGIC_PARA
        self.dalga_no = 0
        self.oyun_bitti = False
        self.secili_kule_tipi = None
        
        self.dusmanlar = []
        self.kuleler = []
        self.bekleyen_dusmanlar = []
        
        self.log_dosyasi = open("savunma_gunlugu.txt", "w", encoding="utf-8")
        self.logla("Simülasyon Başladı. Tema: 'Fantastik Kule Savunması'.")

        self.gorselleri_yukle()
        self.arayuz_kur()
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.oyun_dongusu)
        self.timer.start(30)
        self.spawn_timer = 0
    
    def gorselleri_yukle(self):
        """Tüm görselleri belleğe QPixmap olarak yükler. Dosya yollarını kontrol edin!"""
        # Kuleler
        self.gorsel_taret_kule = QPixmap("assets/Okcu.png")
        self.gorsel_sahi_kule = QPixmap("assets/Topcu.png")
        self.gorsel_dondurma_kule = QPixmap("assets/Buz.png")
        
        # Düşmanlar
        self.gorsel_goblin = QPixmap("assets/Standart.png")
        self.gorsel_sovalye = QPixmap("assets/Zirhli.png")
        self.gorsel_ejderha = QPixmap("assets/Ucan.png")
        
        # Harita
        self.gorsel_harita = QPixmap("assets/Harita_Zemini.png")
        self.gorsel_yol_dokusu = QPixmap("assets/Yol_Dokusu.png") 

    def arayuz_kur(self):
        merkez_widget = QWidget()
        self.setCentralWidget(merkez_widget)
        ana_layout = QHBoxLayout(merkez_widget)

        self.oyun_alani = OyunAlani(self)
        self.oyun_alani.setMinimumSize(800, 600)
        ana_layout.addWidget(self.oyun_alani, 4)

        panel = QFrame()
        panel.setStyleSheet("background-color: #333; color: white;")
        panel_layout = QVBoxLayout(panel)
        ana_layout.addWidget(panel, 1)

        self.lbl_bilgi = QLabel(f"Altın: {self.para}\nKale Canı: {self.can}%\nDalga: {self.dalga_no}")
        self.lbl_bilgi.setFont(QFont("Arial", 12, QFont.Bold))
        panel_layout.addWidget(self.lbl_bilgi)

        # Kule Butonları (Yeni İsimler)
        self.btn_lazer = QPushButton("Taret Kulesi (50 Altın)")
        self.btn_lazer.clicked.connect(lambda: self.kule_sec("Lazer"))
        panel_layout.addWidget(self.btn_lazer)

        self.btn_emp = QPushButton("Dondurma Kulesi (70 Altın)")
        self.btn_emp.clicked.connect(lambda: self.kule_sec("EMP"))
        panel_layout.addWidget(self.btn_emp)

        self.btn_roket = QPushButton("Şahi Kulesi (75 Altın)")
        self.btn_roket.clicked.connect(lambda: self.kule_sec("Roket"))
        panel_layout.addWidget(self.btn_roket)

        self.btn_dalga = QPushButton("Dalgayı Başlat")
        self.btn_dalga.setStyleSheet("background-color: green; font-weight: bold;")
        self.btn_dalga.clicked.connect(self.sonraki_dalga)
        panel_layout.addWidget(self.btn_dalga)
        
        panel_layout.addStretch()

    def kule_sec(self, tip):
        self.secili_kule_tipi = tip
        print(f"Seçilen Kule: {tip}")

    def kule_insaa_et(self, x, y):
        if not self.secili_kule_tipi: return

        yeni_kule = None
        
        # Sınıf Eşleştirme
        if self.secili_kule_tipi == "Lazer":
            yeni_kule = TaretKulesi()
        elif self.secili_kule_tipi == "EMP":
            yeni_kule = DondurmaKulesi()
        elif self.secili_kule_tipi == "Roket":
            yeni_kule = SahiKulesi()
        
        if yeni_kule is None: return # Seçim yapılmadıysa çık

        maliyet = yeni_kule.maliyet
        
        if self.para >= maliyet:
             # Basit çarpışma kontrolü
            for k in self.kuleler:
                if abs(k['x'] - x) < 30 and abs(k['y'] - y) < 30:
                    return

            self.para -= maliyet
            self.kuleler.append({'nesne': yeni_kule, 'x': x, 'y': y})
            self.logla(f"Kullanıcı ({x},{y}) konumuna {yeni_kule.ad} inşa etti. Kalan Para: {self.para}")
            self.lbl_bilgi.setText(f"Altın: {self.para}\nKale Canı: {self.can}%\nDalga: {self.dalga_no}")
            self.secili_kule_tipi = None
        else:
            print("Yetersiz Para!")

    def sonraki_dalga(self):
        if len(self.dusmanlar) > 0 or len(self.bekleyen_dusmanlar) > 0:
            return

        self.dalga_no += 1
        
        # Yeni sınıf adları ile dalgaları oluşturma
        if self.dalga_no == 1:
            self.bekleyen_dusmanlar = [
                Goblin(101), Goblin(102),
                Sovalye(103), Ejderha(104)
            ]
        elif self.dalga_no == 2:
            self.bekleyen_dusmanlar = [
                Goblin(201), Ejderha(202), Sovalye(203),
                Goblin(204), Sovalye(205), Ejderha(206)
            ]
        else:
            self.logla("Tüm Dalgalar Bitti! KAZANDINIZ!")
            QMessageBox.information(self, "Zafer", "Kaleyi Başarıyla Savundunuz!")
            self.oyun_bitti = True
            return

        self.logla(f"Dalga {self.dalga_no} Başladı. Gelen Düşman Sayısı: {len(self.bekleyen_dusmanlar)}")

    def oyun_dongusu(self):
        if self.oyun_bitti: return

        dt = 0.03
        
        # ... (Düşman Doğurma, Hareketi, Kule Atışları ve Temizleme mantığı) ...
        
        # 1. Düşman Doğurma (Spawn)
        self.spawn_timer += dt
        if self.bekleyen_dusmanlar and self.spawn_timer > 2.0:
            yeni_dusman = self.bekleyen_dusmanlar.pop(0)
            yeni_dusman.x = YOL_KOORDINATLARI[0][0]
            yeni_dusman.y = YOL_KOORDINATLARI[0][1]
            yeni_dusman.hedef_nokta_index = 1
            self.dusmanlar.append(yeni_dusman)
            self.logla(f"Düşman {yeni_dusman.ad} ağa sızdı.")
            self.spawn_timer = 0

        # 2. Düşman Hareketi
        silinecek_dusmanlar = []
        for d in self.dusmanlar:
            d.guncelle(dt)

            hedef_x, hedef_y = YOL_KOORDINATLARI[d.hedef_nokta_index]
            dx = hedef_x - d.x
            dy = hedef_y - d.y
            mesafe = math.sqrt(dx**2 + dy**2)
            
            if mesafe > 0:
                hareket = d.hiz * dt
                if hareket >= mesafe:
                    d.x = hedef_x
                    d.y = hedef_y
                    d.hedef_nokta_index += 1
                    if d.hedef_nokta_index >= len(YOL_KOORDINATLARI):
                        self.can -= d.hasar_miktari
                        self.logla(f"{d.ad} kaleye ulaştı! Hasar: {d.hasar_miktari}. Kalan Can: {self.can}")
                        silinecek_dusmanlar.append(d)
                else:
                    d.x += (dx / mesafe) * hareket
                    d.y += (dy / mesafe) * hareket

        # 3. Kule Atışları
        for k in self.kuleler:
            kule_obj = k['nesne']
            kule_obj.bekleme_suresi -= dt
            
            if kule_obj.bekleme_suresi <= 0:
                dusman_konumlari = {d: (d.x, d.y) for d in self.dusmanlar}
                menzildekiler = kule_obj.menzildekileri_bul(self.dusmanlar, k['x'], k['y'], dusman_konumlari)
                
                if menzildekiler:
                    hedef, _ = menzildekiler[0]
                    
                    if isinstance(kule_obj, SahiKulesi):
                        kule_obj.ates_et(hedef, self.dusmanlar, dusman_konumlari, self.logla)
                    else:
                        kule_obj.ates_et(hedef, self.logla)
                    
                    kule_obj.bekleme_suresi = kule_obj.atis_hizi

        # 4. Ölü Düşmanları Temizle
        for d in self.dusmanlar:
            if d.can <= 0:
                if d not in silinecek_dusmanlar:
                    self.para += d.odul
                    self.logla(f"{d.ad} imha edildi. Ödül: {d.odul}. Toplam Para: {self.para}")
                    silinecek_dusmanlar.append(d)

        for d in silinecek_dusmanlar:
            if d in self.dusmanlar:
                self.dusmanlar.remove(d)

        # 5. Oyun Durumu Kontrolü
        if self.can <= 0:
            self.oyun_bitti = True
            self.logla("Kale çöktü. KAYBETTİNİZ.")
            QMessageBox.critical(self, "Oyun Bitti", "Kaleniz Ele Geçirildi!")

        self.lbl_bilgi.setText(f"Altın: {self.para}\nKale Canı: {self.can}%\nDalga: {self.dalga_no}")
        self.oyun_alani.update()

    def logla(self, mesaj):
        self.log_dosyasi.write(mesaj + "\n")
        self.log_dosyasi.flush()
        print(mesaj) 

    def closeEvent(self, event):
        self.log_dosyasi.close()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    pencere = AnaPencere()
    pencere.show()
    sys.exit(app.exec())