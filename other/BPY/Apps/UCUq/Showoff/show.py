import base64  # noqa: I001
import collections
from enum import IntEnum, auto
import random
import socket
import struct
import time
import types
import zlib

import ucuq

from shared import (
  RAINBOW as RAINBOW_,
  getRainbowColor as getRainbowColor_
)

W_COUNTDOWN_ = "ShowCountdown"

KIT_COUNT = 3

SHOW_SITES = ("Left", "Middle", "Right")
SHOW_SITES_INPUT = tuple(f"Show{site}Device" for site in SHOW_SITES)

_COUNTDOWN_COMMIT_DELAY = 2/3

_parts = None
_lastCommitTimestamp = 0


def setParts_():
  parts = collections.OrderedDict((name, ucuq.Multi()) for name in ('buzzers', 'rings', 'panels', 'screens', 'uppers', 'lowers'))

  kits = ucuq.Multi()

  for device in ucuq.getDevice():
    kits.add(ucuq.ravel(device=device))

  for kit in kits:
    for (_, value), param in zip(parts.items(), kit.get("BRPSUL")):
      value.add(param)

  parts['kits'] = kits

  return types.SimpleNamespace(**parts)


def getParts():
  return _parts


def _computeNtpOffset(ntpServer="fr.pool.ntp.org", samples=8) -> float:
  ntpToUnixNs = 2208988800 * 1_000_000_000

  packet = bytearray(48)
  packet[0] = 0b00011011  # LI = 0, VN = 3, Mode = 3
  
  bestOffsetNs = 0
  minDelayNs = float('inf')
  
  with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
    sock.settimeout(1.5)
    
    for _ in range(samples):
      try:
        t1 = time.time_ns()
        sock.sendto(packet, (ntpServer, 123))
        data, _ = sock.recvfrom(48)
        t4 = time.time_ns()
        
        t2Int, t2Frac = struct.unpack("!II", data[32:40])
        t3Int, t3Frac = struct.unpack("!II", data[40:48])
        
        t2 = int((t2Int * 1_000_000_000) + (t2Frac * 1_000_000_000) // 2**32) - ntpToUnixNs
        t3 = int((t3Int * 1_000_000_000) + (t3Frac * 1_000_000_000) // 2**32) - ntpToUnixNs
        
        delayNs = (t4 - t1) - (t3 - t2)
        
        if delayNs < minDelayNs:
          minDelayNs = delayNs
          bestOffsetNs = ((t2 - t1) + (t3 - t4)) // 2
          
      except (TimeoutError, OSError):
        continue
        
  if minDelayNs == float('inf'):
    raise RuntimeError("Impossible de contacter le serveur NTP de manière fiable.")
    
  return bestOffsetNs / 1_000_000_000


def getNtpTime() -> float:
  return (time.time_ns() / 1_000_000_000) + _ntpOffset


def ntpSleepUntil(timestamp: float):
  while True:
    currentNtpTime = getNtpTime()
    remaining = timestamp - currentNtpTime
    
    if remaining <= 0:
      break
      
    if remaining > 0.003:
      time.sleep(remaining - 0.0015)  # Réveil anticipé pour ne pas rater la cible
    else:
      pass


_ntpOffset = 0

  
def connect(deviceList):
  global _ntpOffset, _parts
  
  _ntpOffset = _computeNtpOffset()
  
  print(f"Décalage horaire : {_ntpOffset} s.")
  
  ucuq.setDevice(deviceList)

  _parts = setParts_()

  ucuq.ntpSync()
  
  return _ntpOffset

_prevTimestamp = 0

_checkpoint = 0

class _State(IntEnum):
  PENDING = auto()
  PLAYING = auto()
  STOPPING = auto()
  SUSPENDED = auto()
  DISABLED = auto()

_state = _State.PENDING
_suspendTimestamp = 0
_suspendDelta = 0
_suspendCallback = None

class State(IntEnum):
  STOP = auto()
  SUSPEND = auto()
  RESUME = auto()
  DISABLE = auto()


def setState(state: State, callback = None):
  global _state, _suspendTimestamp, _suspendDelta, _suspendCallback

  match state:
    case State.STOP:
      if _state != _State.PENDING:
        _state = _State.STOPPING
      else:
        _suspendDelta = 0
    case State.SUSPEND:
      _suspendTimestamp = getNtpTime()
      _suspendCallback = callback
      _state = _State.SUSPENDED
    case State.RESUME:
      _suspendDelta += getNtpTime() - _suspendTimestamp
      _state = _State.PLAYING
    case State.DISABLE:
      _state = _State.DISABLED
    case _:
      raise(ValueError)


def toggleSuspendRestart(callback = None):
  global _checkpoint
  if _state == _State.PLAYING:
    setState(State.SUSPEND, callback)
    return True
  else:
    setState(State.RESUME)
    _checkpoint = 0
    return False


def ucuqSleepUntil(timestamp, commitDelay):
  global _lastCommitTimestamp, _prevTimestamp, _checkpoint, _state, _suspendDelta, _suspendCallback

  if _state == _State.PENDING:
    _suspendDelta = 0
    _state = _State.PLAYING

  while _state == _State.SUSPENDED:
    if _suspendCallback is not None:
      _suspendCallback()
      _suspendCallback = None
    time.sleep(0)

  if _state == _State.STOPPING:
    _state = _State.PENDING

    return False

  timestamp += _suspendDelta

  if timestamp - _prevTimestamp != 0:
    ucuq.ntpSleepUntil(timestamp)
    _prevTimestamp = timestamp

    if commitDelay > 0:
      if _lastCommitTimestamp == 0:
        _lastCommitTimestamp = timestamp
      if timestamp - _lastCommitTimestamp > commitDelay:
        _lastCommitTimestamp = timestamp
        ucuq.commit()

      if _state != _State.DISABLED and _checkpoint + 3 < timestamp:
        _checkpoint = timestamp
        ntpSleepUntil(timestamp - .75)

  return True


DIGITS_ = (
  "708898A8C88870",
  "20602020202070",
  "708808304080f8",
  "f8081030088870",
  "10305090f81010",
  "f880f008088870",
  "708880f0888870",
  "f8081020404040",
  "70888870888870",
  "70888878088870",
)


def _countdownScreenEvents(screen):
  for i in range(5, 0, -1):
    screen.draw(DIGITS_[i], 8, 48, 0, mul=9).show(),
    yield 1


def _countdownRingEvents(ring):
  leds = [False] * ucuq.ravel.RING_SIZE

  for i in range(5, 0, -1):
    for c in range(2, 10):
      color=(1,1,1) if leds[c % ucuq.ravel.RING_SIZE] else (0,0,0)
      ring.setValue(c, color).write()
      leds[c%8] = not leds[c%8]
      yield 1/8


def _countdownGauge():
  patterns = (
    lambda i, gauge: ((i,) + gauge)[:16],
    lambda i, gauge: ((15 - i,) + gauge)[:16],
    lambda _, gauge: ((0,) + gauge)[:16]
  )

  gauge = ()

  for pattern in patterns:
    for i in range(16):
      gauge = pattern(i, gauge)
      yield gauge

  yield None


def _countdownPanelEvents(panel):
  gaugeGenerator = _countdownGauge()

  gauge = next(gaugeGenerator)

  while gauge is not None:
    panel.moveTo(0,0).putUpwardGauges(0, gauge)
    yield 5/48
    gauge = next(gaugeGenerator)


def countdownIfRequested(dom, timestamp, parts):
  if dom.getValue(W_COUNTDOWN_) != "true":
      return timestamp

  ucuq.gcCollect()
  
  parts.panels.uploadUpwardGaugeChars()
  
  cb = ucuq.setCommitBehavior(ucuq.CB_MANUAL)
  
  ucuqSleepUntil(timestamp, 0)

  parts.rings.flash()
  parts.rings.fill((1,1,1)).write()
  parts.panels.backlightOn()

  duration = ucuq.dispatchEvents(
    (
      _countdownRingEvents(parts.rings),
      _countdownScreenEvents(parts.screens),
      _countdownPanelEvents(parts.panels),
    ),
    lambda report: ucuqSleepUntil(timestamp + report.cumul, _COUNTDOWN_COMMIT_DELAY)
  )

  timestamp += duration

  parts.screens.fill(0).show()
  parts.rings.fill((0,0,0)).write()
  parts.panels.clear().backlightOff()
  
  ucuq.setCommitBehavior(cb)
  
  ucuq.gcCollect()
  
  return timestamp + 0.5


def unpack(data):
  return zlib.decompress(base64.b64decode(data)).decode()


def displayRingGauges(parts, addendum="  "):
  parts.kits.displayRingGauges(addendum=addendum)  


def turnOffAndScrollDown(timestamp, parts):
  offset = random.randrange(len(RAINBOW_))
  
  for i in range(offset, ucuq.ravel.RING_SIZE + offset):
    parts.rings.setValue(i, getRainbowColor_(i, 7))
    
  parts.rings.write()

  cb = ucuq.setCommitBehavior(ucuq.CB_MANUAL)
    
  for i in range(64):
    parts.rings.setValue(i // ucuq.ravel.RING_SIZE + offset, (0,0,0)).write()
    parts.screens.scroll(0, 1).show()
    parts.kits.displayRingGauges()
    timestamp += 0.015
    ucuqSleepUntil(timestamp, 0.05) 

  ucuq.setCommitBehavior(cb)
    
  return timestamp
    
def syncTest():
  parts = getParts()

  for i in range(3):  
    parts.screens[i].draw(DIGITS_[i+1], 8, 48, 0, mul=9).show(),
  
  timestamp = getNtpTime() + 1.5
  
  ucuqSleepUntil(timestamp, 0)
  
  parts.rings.flash()
  
  ucuqSleepUntil(timestamp + 1,0)
  
  parts.rings.flash()

  parts.screens.fill(0).show()
