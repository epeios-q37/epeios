import ucuq

import show

from shared import RAINBOW as RAINBOW_, RGB_MAX as RGB_MAX_, getRainbowColor as getRainbowColor_
from show import ucuqSleepUntil as _ucuqSleepUntil

DELAY_ = 0.09
REPEAT_ = 3

W_SCHEMES = "ColorSchemes"
W_DELAY = "ColorDelay"
W_DELAY_DISPLAY = "ColorDelayDisplay"
W_REPEAT = "ColorRepeat"
W_REPEAT_DISPLAY = "ColorRepeatDisplay"

COMMIT_DELAY_ = 2/3

class Colors_:
  def __init__(self, parts):
    self.parts_ = parts

  def set(self, x, y, col):
    x = x % 12
    index = x // 4
    x = x % 4
    self.parts_.rings[index].setValue(x if y == 0 else -x - 1, col)
    
    return self
    
  def fill(self, col):
    self.parts_.rings.fill(col)

    return self
    
  def write(self):
    self.parts_.rings.write()
    show.displayRingGauges(self.parts_)
    
    return self
  

def screenRGB_(screen,color):
  return screen.fill(0)\
    .rect(0, 63 - color[0] * 63 // RGB_MAX_, 42, 64, 1, True)\
    .rect(43, 63 - color[1] * 63 // RGB_MAX_, 42, 64, 1, True)\
    .rect(86, 63 - color[2] * 63 // RGB_MAX_, 42, 64, 1, True)


SCHEMES_ = []

# 1
def _(timestamp, delay, _):
  delay /= 1.5
  
  # screens = parts_.screens  # Too slow, will be reintroduced when framebuffer implemented directly in ucuq.
  screens = ucuq.Nothing()

  for color in RAINBOW_:
    _ucuqSleepUntil(timestamp, COMMIT_DELAY_)
    timestamp += delay
    colors_.fill(color)
    colors_.write()
    screenRGB_(screens, color).show()

  colors_.fill((0,0,0))
  screens.fill(0).show()
  return timestamp  

SCHEMES_.append(_)

# 2
def _(timestamp, delay, parts):
  delay /= 1.5
  
  rings = parts.rings
  # screens = parts_.screens  # Too slow, will be reintroduced when framebuffer implemented directly in ucuq.
  screens = ucuq.Nothing()
  
  for r in range(len(RAINBOW_)):
    _ucuqSleepUntil(timestamp, COMMIT_DELAY_)
    timestamp += delay
    for i in range(len(rings)):
      color = RAINBOW_[(r + i * len(RAINBOW_) // len(rings)) % len(RAINBOW_)]
      rings[i].fill(color)
      screenRGB_(screens[i], color)
    colors_.write()
    screens.show()

  colors_.fill((0,0,0))
  screens.fill(0).show()
  
  return timestamp  

SCHEMES_.append(_)

# 3
def _(timestamp, delay, _):
  for x in range(12):
    _ucuqSleepUntil(timestamp, COMMIT_DELAY_)
    timestamp += delay
    colors_.fill((0,0,0))
    col = getRainbowColor_(x, 11)
    colors_.set(x, (x // 4) % 2, col)
    colors_.write()
    
  for x in range(11, -1, -1):
    _ucuqSleepUntil(timestamp, COMMIT_DELAY_)
    timestamp += delay
    colors_.fill((0,0,0))
    col = getRainbowColor_(x, 11)
    colors_.set(x, (x // 4 + 1) % 2, col)
    colors_.write()

  colors_.fill((0,0,0))
  return timestamp  

SCHEMES_.append(_)

# 4
def _(timestamp, delay, _):
  for i in range(12):
    _ucuqSleepUntil(timestamp, COMMIT_DELAY_)
    timestamp += delay
    colors_.fill((0,0,0))
    colors_.set(i, (i // 4) % 2, (10,0,0))
    colors_.set((11 - i), ((11 - i) // 4 + 1) % 2, (0,0,10))
    colors_.write()
    
  for i in range(11, -1, -1):
    _ucuqSleepUntil(timestamp, COMMIT_DELAY_)
    timestamp += delay
    colors_.fill((0,0,0))
    colors_.set(i, (i // 4 + 1) % 2, (10,0,0))
    colors_.set((11 - i), ((11 - i) // 4) % 2, (0,0,10))
    colors_.write()

  colors_.fill((0,0,0))
  return timestamp  
  
SCHEMES_.append(_)

# 5
def _(timestamp, delay, _):
  for i in range(12):
    _ucuqSleepUntil(timestamp, COMMIT_DELAY_)
    timestamp += delay
    colors_.fill((0,0,0))
    col = getRainbowColor_(i, 11)
    colors_.set(i, 0, col).set(i, 1, col)
    colors_.write()

  for i in range(10, -1, -1):
    _ucuqSleepUntil(timestamp, COMMIT_DELAY_)
    timestamp += delay
    colors_.fill((0,0,0))
    col = getRainbowColor_(i, 10)
    colors_.set(i, 0, col).set(i, 1, col)
    colors_.write()

  colors_.fill((0,0,0))
  return timestamp
  
SCHEMES_.append(_)

# 6
def _(timestamp, delay, _):
  for c in range(2):
    for i in range(12):
      _ucuqSleepUntil(timestamp, COMMIT_DELAY_)
      timestamp += delay
      colors_.fill((0,0,0))
      colA = getRainbowColor_(i, 11)
      colB = getRainbowColor_(i + 6, 11)
      if c:
        col1 = colA
        col2 = colB
      else:
        col1 = colB
        col2 = colA
      colors_.set(i, 0, col1).set(i, 1, col1)
      colors_.set(11 - i, 0, col2).set(11 - i, 1, col2)
      colors_.write()
    
  colors_.fill((0,0,0))
  return timestamp  

SCHEMES_.append(_)

## 7
def _(timestamp, delay, _):
  for _ in range(2):
    for i in range(12):
      _ucuqSleepUntil(timestamp, COMMIT_DELAY_)
      timestamp += delay
      colors_.fill((0,0,0))
      col = getRainbowColor_(i, 11)
      colors_.set(i, 0, col).set(i, 1, col)
      colors_.set(6 - i, 0, col).set(6 - i, 1, col)
      colors_.set(6 + i, 0, col).set(6 + i, 1, col)
      colors_.set(12 - i, 0, col).set(12 - i, 1, col)
      colors_.write()
    
  colors_.fill((0,0,0))
  return timestamp  

# SCHEMES_.append(_)

# 7
def _(timestamp, delay, _):
  for i in range(6):
    _ucuqSleepUntil(timestamp, COMMIT_DELAY_)
    timestamp += delay
    col = getRainbowColor_(5 - i, 5)
    colors_.set(i, 0, col).set(11 - i, 0, col).set(i, 1, col).set(11 - i, 1, col)
    colors_.write()
    
  for i in range(5, -1, -1):
    _ucuqSleepUntil(timestamp, COMMIT_DELAY_)
    timestamp += delay
    col = (0,0,0)
    colors_.set(i, 0, col).set(11 - i, 0, col).set(i, 1, col).set(11 - i, 1, col)
    colors_.write()
    
  colors_.fill((0,0,0))
  return timestamp

SCHEMES_.append(_)
    

def launch(timestamp, parts):
  global colors_

  colors_ = Colors_(parts)

  timestamp += 1
  
  _ucuqSleepUntil(timestamp, 0)
  parts.panels.uploadUpwardGaugeChars().backlightOn()

  cb = ucuq.setCommitBehavior(ucuq.CB_MANUAL)
  
  for scheme in SCHEMES_:
    for _ in range(REPEAT_):
      timestamp = scheme(timestamp, DELAY_, parts)
      
  ucuq.setCommitBehavior(cb)
    
  colors_.fill((0,0,0)).write()
  parts.panels.clear().backlightOff()
  
  return timestamp


