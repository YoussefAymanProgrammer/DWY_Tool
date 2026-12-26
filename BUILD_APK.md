# Building DWY Tool as an APK (Android)

**Important safety boundary:** This APK is a **local file processor only**. It does **not** scrape, automate, or log into WhatsApp / Instagram / Messenger. Users must first export their chats using Meta's official tools (WhatsApp "Export chat", Instagram/Facebook "Download Your Information"), transfer the files to their Android device, then open them in DWY Tool.

This keeps you and your users safe from account suspension, ToS violations, and legal risk.

## Recommended approach: Chaquopy (Python for Android) or Kivy + Buildozer

### Option A: Chaquopy (easiest, keeps existing Python code)

Chaquopy lets you run Python code inside an Android app with no rewrite.

**Prerequisites**
- Android Studio installed
- A Python virtual environment with your dependencies

**`app/build.gradle`** (add to the `android` block):
```gradle
android {
    ...
    sourceSets {
        main {
            python {
                srcDirs = ["src"]
            }
        }
    }
    packagingOptions {
        pickFirst "**/libc++_shared.so"
    }
}

dependencies {
    implementation "com.chaquopy:chaquopy:15.1.0"
    implementation "com.chaquopy:chaquopy-stdlib:15.1.0"
    implementation "androidx.appcompat:appcompat:1.6.1"
    implementation "com.google.android.material:material:1.11.0"
}
```

**`app/src/main/java/com/dwytool/MainActivity.java`**:
```java
package com.dwytool;

import android.os.Bundle;
import androidx.appcompat.app.AppCompatActivity;
import com.chaquopy.android.PythonActivity;

public class MainActivity extends PythonActivity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
    }
}
```

**`app/src/main/assets/python/main.py`** (entry point):
```python
import sys, os
from wem_export import gui

if __name__ == "__main__":
    gui.main()
```

**`app/src/main/assets/python/requirements.txt`**:
```
PyYAML==6.0.2
```

Tkinter is **not** available on Android. For the APK GUI you should either:
- Use Chaquopy's built-in Android UI (Java/Kotlin) calling Python for processing, or
- Build a simple Kivy interface that calls the `wem_export` processing functions.

The core processing (`parser.py`, `dataset.py`, `exporters.py`, `security.py`) works unchanged on Android.

### Option B: Kivy + Buildozer

If you want a pure Python GUI on Android:

1. Install buildozer:
```bash
pip install buildozer
```

2. Initialize:
```bash
cd "C:\Users\Youssef\Desktop\DWY APK"
buildozer init
```

3. Edit `buildozer.spec`:
```ini
[app]
title = DWY Tool
package.name = dwytool
package.domain = com.dwytool
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
requirements = python3,kivy,pyyaml
android.permissions = INTERNET,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE
android.api = 33
android.minapi = 21
```

4. Build:
```bash
buildozer -v android debug
```

The APK appears in `bin/`.

## Android permissions to request at runtime

Only request what the app actually needs:
- `READ_EXTERNAL_STORAGE` — to read exported chat files the user selected
- `WRITE_EXTERNAL_STORAGE` — to write the output dataset to the device

**Do not request** internet, contacts, SMS, or accessibility permissions — they are unnecessary and raise red flags.

## File picker flow (safe design)

1. User taps "Select export file" → Android system file picker → user chooses their exported `.txt` / `.json` / extracted folder.
2. User taps "Select output folder" → system folder picker.
3. User enters their phone/username as owner ID (never stored in the APK).
4. App runs `wem_export` processing locally.
5. Output saved to the chosen folder; user can share via Android Share sheet.

## What NOT to put in the APK

- ❌ Your personal phone number / owner_id (hardcoded)
- ❌ API keys, tokens, session cookies
- ❌ WhatsApp Web scraping code (Selenium, Playwright, wppconnect)
- ❌ Real conversation data
- ❌ Network code that calls Meta's servers

## Distributing via GitHub Releases

1. Push **source code only** to GitHub (respect `.gitignore`).
2. Build the APK locally or via GitHub Actions.
3. Attach the `.apk` to a GitHub Release.
4. In the Release notes, state clearly:
   - This app does not connect to WhatsApp/Instagram/Messenger.
   - Users must export their own data via official Meta tools first.
   - The APK can be reverse-engineered; do not embed secrets.

## Testing the APK

1. Export a WhatsApp chat on your phone ("Export chat" → without media).
2. Copy the `.txt` to your phone's Downloads folder.
3. Open DWY Tool APK → select the file → choose output folder → enter your phone number → Process.
4. Verify the output files appear and your messages are highlighted.
