let audioContext = null

function getContext() {
  if (!audioContext) {
    const AudioContextClass = window.AudioContext || window.webkitAudioContext
    if (!AudioContextClass) return null
    audioContext = new AudioContextClass()
  }
  return audioContext
}

export function unlockSound() {
  const context = getContext()
  if (context && context.state === 'suspended') {
    context.resume().catch(() => {})
  }
}

export function playFinishSound() {
  const context = getContext()
  if (!context) return
  if (context.state === 'suspended') {
    context.resume().catch(() => {})
  }

  const start = context.currentTime + 0.02
  for (let i = 0; i < 3; i += 1) {
    const beepStart = start + i * 0.35
    const oscillator = context.createOscillator()
    const gain = context.createGain()
    oscillator.type = 'sine'
    oscillator.frequency.value = 880
    gain.gain.setValueAtTime(0.0001, beepStart)
    gain.gain.exponentialRampToValueAtTime(0.3, beepStart + 0.02)
    gain.gain.exponentialRampToValueAtTime(0.0001, beepStart + 0.25)
    oscillator.connect(gain)
    gain.connect(context.destination)
    oscillator.start(beepStart)
    oscillator.stop(beepStart + 0.3)
  }
}
