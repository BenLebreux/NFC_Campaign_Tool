#include <ESP32Encoder.h>
#include <SPI.h>
#include <TFT_eSPI.h>

// Include the Adafruit FreeFonts (TFT_eSPI automatically includes these via
// TFT_eSPI.h) No manual includes needed.

// ==============================================================================
// CONFIGURATION
// ==============================================================================
#define ENCODER_CLK 22
#define ENCODER_DT 27
#define BUTTON_PIN 0 // CYD built-in BOOT button
#define ROTARY_SW_PIN 35 // Rotary Encoder Switch Pin (CN2 JST Port)

// CYD Hardware Revision BGR Fix
// Set this to 1 if Red and Blue are swapped (e.g., Parchment looks Blue)
#define SWAP_BGR 1

TFT_eSPI tft = TFT_eSPI();
#if SWAP_BGR
#define C565(r, g, b) tft.color565(b, g, r)
#else
#define C565(r, g, b) tft.color565(r, g, b)
#endif

// Theme Colors (Classic Parchment Monster Manual)
#define COLOR_PARCHMENT C565(245, 229, 192)
#define COLOR_INK C565(40, 25, 20)
#define COLOR_CRIMSON C565(139, 0, 0)
#define COLOR_GOLD C565(218, 165, 32)

// Sprite Viewport (Width reduced to 220 to provide 10px margins on left/right
// for borders!)
#define SPRITE_W 220
#define SPRITE_H 270

TFT_eSprite viewport = TFT_eSprite(&tft);
ESP32Encoder encoder;

// ==============================================================================
// GLOBAL STATE
// ==============================================================================
long lastReportedPos = 0;
int scroll_y = 0;
String currentTitle = "D&D Campaign Vault";
String currentDesc =
    "\n\n   Awaiting magical linkage...\n\n   Place a miniature upon the\n   "
    "scanner to reveal its\n   secrets.";

bool backlightOn = true;
unsigned long lastActivityTime = 0;
const unsigned long INACTIVITY_TIMEOUT = 15000; // 15 seconds of inactivity before turning off backlight

// 4-Bit Palette Map
uint16_t cmap[16];

// ==============================================================================
// TEXT WRAPPING UTILITY
// ==============================================================================
String wrapText(String text, int maxWidth) {
  String wrapped = "";
  String currentLine = "";
  String word = "";

  int len = text.length();
  for (int i = 0; i <= len; i++) {
    char c = (i < len) ? text.charAt(i) : ' ';

    if (c == ' ' || c == '\n' || i == len) {
      String testLine =
          currentLine +
          (currentLine.length() > 0 && word.length() > 0 ? " " : "") + word;

      if (viewport.textWidth(testLine) > maxWidth && currentLine.length() > 0) {
        wrapped += currentLine + "\n";
        currentLine = word;
      } else {
        currentLine = testLine;
      }

      if (c == '\n') {
        wrapped += currentLine + "\n";
        currentLine = "";
      }
      word = "";
    } else {
      word += c;
    }
  }
  if (currentLine.length() > 0)
    wrapped += currentLine;
  return wrapped;
}

// ==============================================================================
// RENDERING
// ==============================================================================
void drawStaticUI() {
  // Draw Top Header Background
  tft.fillRect(0, 0, 240, 50, COLOR_PARCHMENT);

  // Fancy double border for Header
  tft.drawRect(2, 2, 236, 46, COLOR_CRIMSON);
  tft.drawRect(3, 3, 234, 44, COLOR_GOLD);

  // Header Text
  tft.setFreeFont(&FreeSerif12pt7b);
  tft.setTextColor(COLOR_CRIMSON);
  tft.setTextSize(1);

  // Truncate title if it exceeds header width
  String displayTitle = currentTitle;
  int maxWidth = 205; // 236px total width - 15px padding
  if (tft.textWidth(displayTitle) > maxWidth) {
    while (displayTitle.length() > 0 &&
           tft.textWidth(displayTitle + "...") > maxWidth) {
      displayTitle.remove(displayTitle.length() - 1);
    }
    displayTitle += "...";
  }

  tft.setCursor(15, 32);
  tft.print(displayTitle);

  // Draw the Main Body Background
  tft.fillRect(0, 50, 240, 270, COLOR_PARCHMENT);

  // Draw vertical borders OUTSIDE the sprite so they never scroll
  tft.drawLine(2, 50, 2, 320, COLOR_CRIMSON);
  tft.drawLine(3, 50, 3, 320, COLOR_GOLD);
  tft.drawLine(237, 50, 237, 320, COLOR_CRIMSON);
  tft.drawLine(236, 50, 236, 320, COLOR_GOLD);

  // Bottom horizontal border
  tft.drawLine(2, 318, 237, 318, COLOR_GOLD);
  tft.drawLine(2, 319, 237, 319, COLOR_CRIMSON);
}

void drawViewport() {
  // Using 4-bit palette indexes: 0 = PARCHMENT, 1 = INK
  viewport.fillSprite(0);
  viewport.setFreeFont(&FreeSerif9pt7b);
  viewport.setTextColor(1);
  viewport.setTextSize(1);

  String displayString = currentDesc;
  displayString.replace("|", "\n");

  // Custom word wrap to prevent splitting words (leaving 10px padding on the
  // right)
  displayString = wrapText(displayString, SPRITE_W - 10);

  // Base cursor for body text
  viewport.setCursor(5, 20 + scroll_y);
  viewport.print(displayString);

  viewport.pushSprite(10, 50);
}

// ==============================================================================
// MAIN LOGIC
// ==============================================================================
void setup() {
  Serial.begin(115200);

  // 1. Setup Screen
  pinMode(21, OUTPUT);
  digitalWrite(21, HIGH); // Backlight on
  tft.init();
  tft.setRotation(0);

  // 2. Setup Sprite Viewport using 4-bit palette!
  // This uses only 29KB of RAM and perfectly preserves 16-bit colors without
  // BGR distortion!
  viewport.setColorDepth(4);
  void *spritePtr = viewport.createSprite(SPRITE_W, SPRITE_H);

  if (spritePtr == nullptr) {
    tft.fillScreen(TFT_BLACK);
    tft.setCursor(10, 50);
    tft.setTextColor(TFT_RED);
    tft.println("FATAL: RAM limit exceeded even for 4-bit!");
    return;
  }

  // Define our 16-color palette
  cmap[0] = COLOR_PARCHMENT;
  cmap[1] = COLOR_INK;
  cmap[2] = COLOR_CRIMSON;
  cmap[3] = COLOR_GOLD;
  viewport.createPalette(cmap, 16);

  // Disable native TFT_eSPI wrapping because we wrote our own!
  viewport.setTextWrap(false);

  // 3. Setup Hardware Rotary Encoder
  ESP32Encoder::useInternalWeakPullResistors = puType::up;
  encoder.attachHalfQuad(ENCODER_DT, ENCODER_CLK);
  encoder.setCount(0);

  // 4. Setup BOOT Button & Rotary Switch Button
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pinMode(ROTARY_SW_PIN, INPUT_PULLUP);

  // 5. Setup Touch Calibration
  uint16_t calData[5] = { 280, 3600, 380, 3600, 6 };
  tft.setTouch(calData);

  lastActivityTime = millis();

  // Initial draw
  drawStaticUI();
  drawViewport();
}

void loop() {
  bool activityDetected = false;

  // Check for new incoming statblocks over USB Serial
  if (Serial.available()) {
    String payload = Serial.readStringUntil('\n');
    activityDetected = true;

    // Wake up if screen is off
    if (!backlightOn) {
      digitalWrite(21, HIGH);
      backlightOn = true;
    }

    int sep = payload.indexOf('|');

    if (sep != -1) {
      currentTitle = payload.substring(0, sep);
      currentDesc = payload.substring(sep + 1);

      // Forcefully strip any invisible leading/trailing whitespace or carriage
      // returns!
      currentTitle.trim();
      currentDesc.trim();
    } else {
      currentTitle = "System";
      currentDesc = payload;
      currentDesc.trim();
    }

    // Reset scroll when new card is scanned or reset
    scroll_y = 0;
    encoder.setCount(0);
    lastReportedPos = 0;

    // Redraw everything in case CYD screen artifacts remain
    drawStaticUI();
    drawViewport();
  }

  // Check hardware pulse counter for encoder spins
  long currentCount = encoder.getCount();
  if (currentCount != lastReportedPos) {
    long diff = currentCount - lastReportedPos;
    lastReportedPos = currentCount;
    activityDetected = true;

    // Wake up if screen is off
    if (!backlightOn) {
      digitalWrite(21, HIGH);
      backlightOn = true;
    }

    // Adjust scroll offset
    scroll_y += (diff * 20);

    // Boundaries
    if (scroll_y > 0)
      scroll_y = 0;
    if (scroll_y < -600)
      scroll_y = -600;

    drawViewport();
  }

  // Check touch screen for scrolling and tap-to-reset (header tap)
  uint16_t t_x = 0, t_y = 0;
  bool pressed = tft.getTouch(&t_x, &t_y);
  static bool lastPressed = false;
  static uint16_t lastTouchY = 0;

  if (pressed) {
    activityDetected = true;

    // Wake up screen if off
    if (!backlightOn) {
      digitalWrite(21, HIGH);
      backlightOn = true;
      lastPressed = true;
      lastTouchY = t_y;
      delay(50); // Small debounce
    } else {
      // If we touch the header area (y < 50), trigger reset/click
      if (!lastPressed && t_y < 50) {
        Serial.println("CLICK");
        delay(200); // Debounce
      } else {
        // Handle dragging/scrolling
        if (lastPressed) {
          int diff = (int)t_y - (int)lastTouchY;
          if (abs(diff) > 2) { // Deadzone
            scroll_y += diff;
            if (scroll_y > 0)
              scroll_y = 0;
            if (scroll_y < -600)
              scroll_y = -600;
            drawViewport();
            lastTouchY = t_y;
          }
        }
      }
      lastPressed = true;
    }
  } else {
    lastPressed = false;
  }

  // Check CYD BOOT button (GPIO 0) or Rotary Encoder Switch (GPIO 35) for clicks
  if (digitalRead(BUTTON_PIN) == LOW || digitalRead(ROTARY_SW_PIN) == LOW) {
    delay(200); // Debounce
    if (digitalRead(BUTTON_PIN) == LOW || digitalRead(ROTARY_SW_PIN) == LOW) {
      activityDetected = true;

      // Wake up screen if off
      if (!backlightOn) {
        digitalWrite(21, HIGH);
        backlightOn = true;
      }

      Serial.println("CLICK");
    }
  }

  // Update activity timer
  if (activityDetected) {
    lastActivityTime = millis();
  }

  // Check for inactivity timeout
  if (backlightOn && (millis() - lastActivityTime > INACTIVITY_TIMEOUT)) {
    digitalWrite(21, LOW); // Turn off backlight to save power
    backlightOn = false;
  }
}
