# NEW YEAR KARAOKE PARTY 🎤

เว็บคาราโอเกะภาษาไทยสำหรับปาร์ตี้: แขกสแกน QR Code แล้วส่งลิงก์ YouTube เข้าคิวร่วมกันได้แบบ Real-time โดยไม่ต้องล็อกอินและไม่ใช้ YouTube Data API

## Stack
- FastAPI + Server-Sent Events (SSE)
- YouTube IFrame Player API (ไม่ใช่ YouTube Data API)
- QR Code ผ่านไลบรารี `qrcode` ฝั่งเซิร์ฟเวอร์
- Static HTML/CSS/JS เสิร์ฟจาก FastAPI
- Deploy ได้บน Render; GitHub ใช้เก็บ source และ GitHub Actions ตรวจ syntax

## ทดลองในเครื่อง
ต้องมี Python 3.11+

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
เปิด http://127.0.0.1:8000

## Deploy แบบ Public
1. ใช้ GitHub repository นี้เก็บ source code
2. สมัคร/เข้าสู่ระบบ Render แล้วเลือก **New > Web Service > Build and deploy from a Git repository**
3. เลือก repository นี้ แล้วกำหนด:
   - Runtime: Python
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Deploy แล้วเปิด URL HTTPS ที่ Render ให้มา

> GitHub Pages ไม่สามารถรัน Python Backend หรือ SSE ได้ จึงใช้ GitHub เป็น source control และ Render เป็น runtime ของเว็บแอป

## ฟีเจอร์
- สร้างห้องและรหัสห้องอัตโนมัติ
- QR Code สำหรับให้แขกเข้าร่วม
- เพิ่มเพลงด้วย YouTube URL หรือ Video ID
- อัปเดตคิวทุกอุปกรณ์ผ่าน SSE
- เล่นเพลงถัดไปเมื่อเพลงจบ (ต้องกดเริ่มเล่นครั้งแรกจากหน้าจอ Host เพื่ออนุญาต autoplay ตามนโยบายเบราว์เซอร์)
- Host ข้ามเพลง ลบเพลง ปิดห้อง และควบคุมด้วย Host Token
- จำกัดคิว 100 เพลงต่อห้อง และป้องกัน URL ที่ไม่ใช่ YouTube

## ข้อจำกัดก่อนใช้งานจริง
- เวอร์ชันเริ่มต้นเก็บห้องและคิวในหน่วยความจำของ process: รีสตาร์ต/Deploy ใหม่แล้วห้องจะหาย และไม่เหมาะกับหลาย instance
- สำหรับงานปาร์ตี้ทั่วไปให้ใช้ Web Service instance เดียว; หากต้องการความคงทนให้เพิ่ม Redis/PostgreSQL และระบบ rate limit
- การเล่นวิดีโอขึ้นกับการอนุญาตฝังวิดีโอของเจ้าของคลิปและข้อกำหนด YouTube; บางคลิปอาจเล่นไม่ได้
- ผู้จัดควรใช้เพลง/วิดีโอที่มีสิทธิ์เผยแพร่และเปิดเล่นในงานตามกฎหมาย/เงื่อนไขแพลตฟอร์ม

## เครดิต
แนวคิดและแรงบันดาลใจด้านระบบห้องเพลง/คิวเพลงอ้างอิงจาก **WaterMusic** โดย Tonwalter888:
https://github.com/Tonwalter888/WaterMusic

โปรเจกต์นี้เป็น starter implementation แยกต่างหาก ไม่ได้นำซอร์สโค้ดของ WaterMusic มาทำซ้ำโดยตรง กรุณาตรวจสอบ License ของต้นทางก่อนนำโค้ดต้นทางมาใช้หรือดัดแปลง

## License
Starter implementation นี้เผยแพร่ภายใต้ MIT License (ดูไฟล์ `LICENSE`).
