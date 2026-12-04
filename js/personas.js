// Personalities: how an AI player plays (and how your own player leans). Chosen for your player at creation;
// every Academy team-mate and opponent gets one.
export const PERSONAS = {
  egoist: { name: 'Egoist', icon: '👑', desc: 'Wants the ball and the goal. Shoots more, may ignore your call, can Overtake you.', call: 0.3, shoot: 1.3, pass: -0.05, dribble: 0.02 },
  maestro: { name: 'Maestro', icon: '🎼', desc: 'Lives to play the pass. Answers a call almost always.', call: 0.9, shoot: 0.9, pass: 0.07, dribble: 0 },
  team: { name: 'Team player', icon: '🤝', desc: 'Always looks for the best-placed man, always answers a call.', call: 1, shoot: 0.95, pass: 0.05, dribble: -0.02 },
  showman: { name: 'Showman', icon: '✨', desc: 'Takes men on. Dribbles more, likes the flashy option in a clash.', call: 0.55, shoot: 1, pass: -0.02, dribble: 0.06 },
  hothead: { name: 'Hothead', icon: '🔥', desc: 'Presses hard, goes to ground, fouls. Tackles in a clash.', call: 0.6, shoot: 1.1, pass: 0, dribble: 0.02 },
  workhorse: { name: 'Workhorse', icon: '🛠', desc: 'Never stops running: tires slowly, presses, covers.', call: 0.8, shoot: 0.9, pass: 0.02, dribble: 0 },
  ice: { name: 'Ice', icon: '🧊', desc: 'Calm in the box and in a clash: reads it better, finishes cooler.', call: 0.75, shoot: 1, pass: 0.02, dribble: 0 },
};
export const PERSONA_KEYS = Object.keys(PERSONAS);
export const persona = pl => PERSONAS[(pl.p || pl).persona] || null;
