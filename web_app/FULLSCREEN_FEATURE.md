# Fullscreen Feature - Web App

## ✅ เพิ่มฟีเจอร์เต็มจอเรียบร้อยแล้ว

ระบบเว็บแอปตอนนี้มีปุ่ม Fullscreen พร้อมใช้งาน!

---

## 🎯 ฟีเจอร์ที่เพิ่ม

### 1. ปุ่ม Fullscreen (2 ที่)

#### ปุ่มที่ 1: หน้า Landing Page
- ✅ ตำแหน่ง: มุมขวาบน
- ✅ ไอคอน: ลูกศรออก (arrows-out)
- ✅ สีขาวโปร่งใส เมื่อ hover จะเป็นสีขาว
- ✅ มี backdrop blur effect

#### ปุ่มที่ 2: Header (ทุกหน้ายกเว้น Landing)
- ✅ ตำแหน่ง: ขวาบนข้างปุ่มตั้งค่า
- ✅ ไอคอน: ลูกศรออก (arrows-out)
- ✅ เปลี่ยนเป็น arrows-in เมื่ออยู่ในโหมดเต็มจอ

---

## 🔧 การทำงาน

### เข้าโหมดเต็มจอ
```
1. กดปุ่ม fullscreen (ไอคอน arrows-out)
2. หรือกด Ctrl+F บนคีย์บอร์ด
3. เว็บแอปจะขยายเต็มจอ
4. ไอคอนเปลี่ยนเป็น arrows-in
```

### ออกจากโหมดเต็มจอ
```
1. กดปุ่ม fullscreen อีกครั้ง (ไอคอน arrows-in)
2. หรือกด ESC บนคีย์บอร์ด
3. หรือกด F11 (ถ้าใช้ F11 เข้าโหมดเต็มจอ)
4. ไอคอนเปลี่ยนกลับเป็น arrows-out
```

---

## ⌨️ Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+F` | Toggle fullscreen (เข้า/ออก) |
| `ESC` | ออกจากโหมดเต็มจอ |
| `F11` | Browser fullscreen (ไม่ใช่ของเรา แต่รองรับ) |

---

## 🌐 Browser Support

| Browser | Support | Notes |
|---------|---------|-------|
| Chrome/Edge | ✅ Full support | requestFullscreen API |
| Firefox | ✅ Full support | requestFullscreen API |
| Safari | ✅ Full support | webkit prefix fallback |
| Mobile browsers | ✅ Limited | บาง browser ไม่รองรับ fullscreen API |

---

## 📝 Technical Details

### JavaScript Functions

#### 1. `updateFullscreenIcons(isFullscreen)`
อัปเดตไอคอนทั้ง 2 ที่ (header และ landing page)

```javascript
function updateFullscreenIcons(isFullscreen) {
    const icons = [
        document.getElementById('fullscreen-icon'),
        document.getElementById('fullscreen-icon-landing')
    ];

    icons.forEach(icon => {
        if (icon) {
            if (isFullscreen) {
                icon.className = icon.className.replace('ph-arrows-out', 'ph-arrows-in');
            } else {
                icon.className = icon.className.replace('ph-arrows-in', 'ph-arrows-out');
            }
        }
    });
}
```

#### 2. `toggleFullscreen()`
เข้า/ออกโหมดเต็มจอ

```javascript
function toggleFullscreen() {
    if (!document.fullscreenElement) {
        // Enter fullscreen
        document.documentElement.requestFullscreen()
            .then(() => updateFullscreenIcons(true))
            .catch(err => {
                // Safari fallback
                if (document.documentElement.webkitRequestFullscreen) {
                    document.documentElement.webkitRequestFullscreen();
                    updateFullscreenIcons(true);
                }
            });
    } else {
        // Exit fullscreen
        document.exitFullscreen()
            .then(() => updateFullscreenIcons(false));
    }
}
```

### Event Listeners

#### Fullscreen Change Events
```javascript
// Standard
document.addEventListener('fullscreenchange', () => {
    updateFullscreenIcons(!!document.fullscreenElement);
});

// Safari/Webkit
document.addEventListener('webkitfullscreenchange', () => {
    updateFullscreenIcons(!!document.webkitFullscreenElement);
});
```

#### Keyboard Shortcut
```javascript
document.addEventListener('keydown', (e) => {
    if (e.key === 'f' && e.ctrlKey) {
        e.preventDefault();
        toggleFullscreen();
    }
});
```

---

## 💡 User Hints

เมื่อโหลดหน้าเว็บ จะมี hint แสดงขึ้นมา 2 วินาที:

```
💡 กด Ctrl+F เพื่อเต็มจอ
```

Hint จะหายไปอัตโนมัติหลัง 5 วินาที

---

## 🎨 UI Elements

### Landing Page Button
```html
<button onclick="toggleFullscreen()"
        class="absolute top-6 right-6 z-20
               text-white/60 hover:text-white
               transition p-3 hover:bg-white/10
               rounded-xl backdrop-blur
               pointer-events-auto"
        title="เต็มจอ (Ctrl+F)">
    <i id="fullscreen-icon-landing" class="ph ph-arrows-out text-3xl"></i>
</button>
```

### Header Button
```html
<button onclick="toggleFullscreen()"
        class="text-slate-400 hover:text-blue-500
               transition p-2 hover:bg-blue-50
               rounded-xl"
        title="เต็มจอ">
    <i id="fullscreen-icon" class="ph ph-arrows-out text-2xl"></i>
</button>
```

---

## 🔍 Testing

### Manual Testing
1. เปิดเว็บ: `http://localhost:8000`
2. ที่หน้า Landing page:
   - กดปุ่มมุมขวาบน → ควรเข้าโหมดเต็มจอ
   - กด ESC → ควรออกจากโหมดเต็มจอ
3. กด "START SCANNING" → ไปหน้าถัดไป
4. ที่ Header:
   - กดปุ่ม fullscreen → ควรเข้าโหมดเต็มจอ
   - กดอีกครั้ง → ควรออกจากโหมดเต็มจอ
5. ทดสอบ keyboard:
   - กด Ctrl+F → toggle fullscreen
   - กด ESC → ออกจากโหมดเต็มจอ

### Browser Console Testing
```javascript
// Check if fullscreen is supported
console.log('Fullscreen supported:', !!document.documentElement.requestFullscreen);

// Check current fullscreen state
console.log('Is fullscreen:', !!document.fullscreenElement);

// Manually toggle
toggleFullscreen();
```

---

## 🐛 Troubleshooting

### ปัญหา: ปุ่มไม่ทำงาน
**สาเหตุ:** Browser ไม่รองรับ Fullscreen API
**แก้ไข:**
- ใช้ F11 แทน
- อัปเดต browser เป็นเวอร์ชันล่าสุด
- ทดสอบบน Chrome/Firefox

### ปัญหา: ไอคอนไม่เปลี่ยน
**สาเหตุ:** JavaScript error หรือ element ไม่พบ
**แก้ไข:**
- เปิด Browser Console ตรวจสอบ error
- Refresh หน้าเว็บ
- ตรวจสอบว่ามี element ID `fullscreen-icon` และ `fullscreen-icon-landing`

### ปัญหา: Ctrl+F ไม่ทำงาน
**สาเหตุ:** Browser override keyboard shortcut
**แก้ไข:**
- ใช้ปุ่ม fullscreen แทน
- หรือใช้ F11

### ปัญหา: Safari ไม่ทำงาน
**สาเหตุ:** Safari ใช้ webkit prefix
**แก้ไข:**
- โค้ดมี fallback สำหรับ Safari อยู่แล้ว
- ถ้ายังไม่ทำงาน ลองใช้ F11

---

## 📱 Mobile Considerations

**หมายเหตุ:** Mobile browsers มีข้อจำกัด:
- iOS Safari: ไม่รองรับ Fullscreen API เต็มรูปแบบ
- Android Chrome: รองรับ แต่อาจมี UI ของ browser แสดง
- แนะนำ: ใช้ "Add to Home Screen" แทนบน mobile

---

## 🚀 Usage in Raspberry Pi Kiosk Mode

เมื่อรันบน Raspberry Pi ในโหมด Kiosk:

```bash
# Chromium kiosk mode
chromium-browser --kiosk --app=http://localhost:8000

# หรือใช้ fullscreen flag
chromium-browser --start-fullscreen http://localhost:8000
```

ในโหมด Kiosk ปุ่ม fullscreen จะยังใช้ได้ แต่อาจไม่จำเป็นเพราะ browser เข้าโหมดเต็มจออยู่แล้ว

---

## ✨ Additional Features

### Auto-hide Cursor (Future Enhancement)
```css
/* ซ่อน cursor เมื่อไม่ได้ใช้งาน */
body.fullscreen {
    cursor: none;
}

body.fullscreen:active,
body.fullscreen:hover {
    cursor: auto;
}
```

### Orientation Lock (Future Enhancement)
```javascript
// Lock to landscape on fullscreen
screen.orientation.lock('landscape').catch(err => {
    console.log('Orientation lock not supported');
});
```

---

## 📋 Summary

**ไฟล์ที่แก้ไข:**
- ✅ `/web_app/index.html` - เพิ่มปุ่ม fullscreen และ JavaScript

**ฟีเจอร์ที่เพิ่ม:**
- ✅ ปุ่ม fullscreen 2 ที่ (Landing + Header)
- ✅ Toggle fullscreen (เข้า/ออก)
- ✅ Auto-update icons
- ✅ Keyboard shortcut (Ctrl+F)
- ✅ ESC support
- ✅ Safari compatibility
- ✅ Hint notification

**การใช้งาน:**
- กดปุ่ม fullscreen หรือ Ctrl+F
- กด ESC เพื่อออก
- ไอคอนเปลี่ยนอัตโนมัติ

🎉 **พร้อมใช้งานแล้ว!**
