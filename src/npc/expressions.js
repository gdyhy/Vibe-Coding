export function createExpressionController(root) {
  const targets = [];
  if (root) {
    root.traverse((obj) => {
      if (obj.isMesh && obj.morphTargetDictionary && obj.morphTargetInfluences) {
        targets.push({
          dict: obj.morphTargetDictionary,
          influences: obj.morphTargetInfluences,
        });
      }
    });
  }

  let blinkTimer = 1.8 + Math.random() * 2.5;
  let blinkPhase = 0;
  let talkPhase = 0;

  function setWeight(keys, value) {
    for (const t of targets) {
      for (const k of keys) {
        if (k in t.dict) {
          t.influences[t.dict[k]] = value;
        }
      }
    }
  }

  function update(dt, { talking = false, mood = 'calm' } = {}) {
    if (!targets.length) return;
    blinkTimer -= dt;
    if (blinkTimer <= 0) {
      blinkPhase += dt * 7.5;
      if (blinkPhase >= Math.PI) {
        blinkPhase = 0;
        blinkTimer = 2.5 + Math.random() * 3.0;
      }
    }
    const blinkVal = blinkPhase > 0 ? Math.sin(blinkPhase) : 0;
    setWeight(['eyeBlinkLeft', 'eyeBlinkRight', 'blink', 'Blink'], blinkVal);

    if (talking) {
      talkPhase += dt * 11.0;
      const jaw = 0.14 + 0.22 * Math.abs(Math.sin(talkPhase));
      setWeight(['jawOpen', 'mouthOpen', 'viseme_aa', 'aa'], jaw);
      setWeight(['browInnerUp', 'browOuterUpLeft', 'browOuterUpRight'], 0.15 + 0.1 * Math.sin(talkPhase * 0.4));
    } else {
      setWeight(['jawOpen', 'mouthOpen', 'viseme_aa', 'aa'], 0);
      setWeight(['browInnerUp', 'browOuterUpLeft', 'browOuterUpRight'], mood === 'greet' ? 0.12 : 0);
    }

    const smileVal = mood === 'smile' || mood === 'greet' ? 0.42 : mood === 'farewell' ? 0.25 : 0.08;
    setWeight(['mouthSmileLeft', 'mouthSmileRight', 'smile', 'Joy'], smileVal);
  }

  return { hasMorphs: targets.length > 0, update };
}
