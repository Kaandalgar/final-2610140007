# F1 – Uçta yapay zekâ ile hareket sınıflandırma

İbrahim Kaan Dalğar | 2610140007 | MAKÜ – İleri Gömülü Sistemler

ESP32, IMU verisini 50 Hz'de Raspberry Pi'ye aktarır. Pi'de çalışan Random Forest modelinin ONNX sürümü durgun, sallama ve döndürme hareketlerini tanır. Sallama kararı oluştuğunda ESP32'ye LED açma komutu, diğer durumlarda kapatma komutu gönderilir. İnternet bağlantısı çıkarım için gerekli değildir.

## Donanım ve haberleşme

| Bağlantı | Pin |
|---|---|
| IMU SDA/SCL | ESP32 GPIO21/GPIO22 |
| IMU VCC/GND | 3.3 V/GND |
| ESP32 TX (GPIO17) | Pi RXD GPIO15 (pin 10) |
| ESP32 RX (GPIO18) | Pi TXD GPIO14 (pin 8) |
| Ortak GND | Pi pin 6 – ESP32 GND |
| LED | GPIO4 – 330 Ω direnç – LED – GND |

Bağlantıları güç kapalıyken yapın. Kartlar kendi USB beslemelerini kullanır; besleme hatlarını birbirine bağlamayın. UART 115200 baud, 8N1, XOR kontrol toplamına sahip çerçeveler kullanır. Pi'nin seri konsolu kapalı, donanım UART'ı açık olmalıdır. Sensör plastik kutuya sabitlenir. Firmware MPU-6050 uyumlu kayıt haritasını kullanır; kimlik doğrulaması ve kalibrasyon ayrıca teyit edilmelidir.

## Klasörler

- `esp32/`: vizede kullanılan ESP-IDF firmware kaynakları.
- `pi/`: veri toplama, özellik çıkarma, eğitim, canlı çıkarım, deney ve servis dosyaları.
- `model/`: 1 saniyelik eğitilmiş ONNX modeli ve sınıf etiketleri.
- `veri/`: 15 gerçek CSV kaydı, kayıt defteri.
- `deney/`: deney logları, grafikler, karşılaştırma tabloları, 0.5 s alternatif model, ölçüm tabloları.
- `deney/test_edilen_kodlar/`: Pi'de gerçek donanımla çalıştırılan özgün kod kopyaları.
- `rapor/`: IEEE konferans formatında final raporu ve sunum PDF dosyaları.

## Kurulum (düzenlenmiş depo)

ESP-IDF terminalinde `esp32/` klasöründen `idf.py set-target esp32`, `idf.py build`, ardından uygun portla `idf.py -p COM7 flash` (COM7 yalnızca örnektir). Çalışan firmware'i sırf teslim için yeniden yüklemek gerekmez.

Pi'de klasörü `/home/kaan/final-2610140007` olarak yerleştirin. Farklı kullanıcı/dizin kullanılıyorsa servis dosyasını uyarlayın.

```bash
cd ~/final-2610140007
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
pip install -r pi/gereksinimler.txt
sudo systemctl stop yz.service  # eski servis seri portu kullanmasın
python3 -u pi/cikarim.py --tetik sallama --sure 45
```

Durgun: LED sönük; sallama: LED yanık; döndürme: LED sönük. Ctrl+C durdurur. Alternatif: `python3 -u pi/cikarim_05s.py --tetik sallama --sure 45`.

Ölçüm dosyalarını ve hazır modeli değiştirmemek için deneyleri depo kopyasında tekrar çalıştırın:

```bash
python3 pi/veri_topla.py --etiket durgun --sure 30 --klasor yeni_veri
python3 pi/egit.py
python3 pi/onnx_dogrula.py
python3 pi/pencere_karsilastir_05s.py
```

Otomatik başlatma (önce elle çalıştırmayı doğrulayın):

```bash
sudo cp pi/yz.service /etc/systemd/system/yz.service
sudo systemctl daemon-reload
sudo systemctl enable --now yz.service
sudo systemctl status yz.service --no-pager
journalctl -u yz.service -f
```

Ctrl+C yalnızca journal takibini sonlandırır; servisi durdurmak için `sudo systemctl stop yz.service`. Kapatma: `sudo poweroff`, ardından kapanışı bekleyip beslemeyi ayırın.

## Sonuçlar

| Pencere | Doğruluk | Macro F1 | Test pencere | İşlem medyanı* | Uçtan uca medyanı |
|---|---:|---:|---:|---:|---:|
| 0.5 s | %99.73 | 0.99729 | 370 | 0.3559 ms | 406.46 ms |
| 1 s | %100 | 1.00000 | 177 | 0.3830 ms | 985.83 ms |

* Özellik çıkarımı + ONNX; ayrı ölçümde yalnız ONNX medyanı 0.0574 ms. Uçtan uca sonuç, görsel hareket başlangıcından LED yanışına 10 denemenin medyanıdır. Kamera kare zamanları kullanılmıştır, sabit 240 FPS varsayılmamıştır. Ana aktarım modeli 1 s'dir; 0.5 s daha düşük gecikmeli alternatiftir.

22.512 ham örnek, 15 kayıt, her sınıf 5 kayıt. Dosya bazlı bölme: her sınıfın ilk 4 kaydı eğitim, sonuncusu test. Model 100 ağaçlı Random Forest, max_depth=10, seed=0; 28 özellik. Güven eşiği %80, aynı yüksek güvenli tahmin iki kez gerekli. Düşük güven durumunda mevcut karar korunur.

## Deney durumu ve sınırlar

Gerçek Pi'de özgün düz klasör yapısında canlı LED, UART ACK, bağlantı kesintisi sonrası toparlanma ve yeniden başlatma sonrası systemd çalışması test edilmiştir. Bu depoda dosyalar yeniden düzenlendi, yol ayarları ve günlükleme eklendi. 21 Aralık 2026 tarihinde GitHub'dan klonlanan düzenlenmiş sürüm, gerçek Pi üzerinde 45 saniyelik canlı testte doğrulandı; üç sınıf, fiziksel LED, ACK ve CSV kaydı çalıştı. Mevcut Python sanal ortamı kullanılarak systemd servisi yeni klasöre taşındı. Pi yeniden başlatıldıktan sonra otomatik çalışma ve fiziksel LED kontrolü doğrulandı. Özgün kodlar ve eski servis yedeği saklandı. UART tamamen koparsa ESP32'ye LED kapatma komutunun ulaşması garanti değildir. Kayıtlar tek oturumdan olduğundan farklı kullanıcı ve cihazlara genelleme kanıtlanmamıştır. Kayıt defterindeki kişi/not alanlarını teslimden önce doğrulayın. Kamera dosyaları büyük boyut ve kişisel içerik nedeniyle dahil edilmemiştir; ölçüm tablosu saklanmıştır. Final yönergesi güç verilmesinden itibaren 2–3 dakikalık kesintisiz demo kaydı istemektedir.

Kod ve rapor düzenleme sırasında ChatGPT desteği kullanılmıştır; donanım deneyleri ve nihai doğrulama öğrencinin sorumluluğundadır.
