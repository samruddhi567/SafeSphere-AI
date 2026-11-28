/**
 * Web Audio API Industrial Warning Chime (zero external audio assets).
 * Safe against browser autoplay policies.
 */
export function playCriticalSiren() {
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext
    if (!AudioCtx) return
    const ctx = new AudioCtx()

    const notes = [880, 660, 880, 660]
    notes.forEach((freq, idx) => {
      const osc = ctx.createOscillator()
      const gain = ctx.createGain()
      osc.type = 'triangle'
      osc.frequency.setValueAtTime(freq, ctx.currentTime + idx * 0.18)

      gain.gain.setValueAtTime(0.001, ctx.currentTime + idx * 0.18)
      gain.gain.exponentialRampToValueAtTime(0.18, ctx.currentTime + idx * 0.18 + 0.03)
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + idx * 0.18 + 0.16)

      osc.connect(gain)
      gain.connect(ctx.destination)
      osc.start(ctx.currentTime + idx * 0.18)
      osc.stop(ctx.currentTime + idx * 0.18 + 0.17)
    })
  } catch {
    // Ignore if browser blocks audio before user interaction
  }
}
