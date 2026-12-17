/** Run with Node.js >=22 and the Python package installed. */
import {callCognitiveResearch} from '../integration/agency-bridge.mjs';

const inspection = await callCognitiveResearch({action: 'inspect'});
const composition = await callCognitiveResearch({
  action: 'compose', patterns: [
    'planning', 'tool_use', 'critic_reviewer', 'reflection', 'self_assemble', 'effecto_motor',
  ],
});
const routing = await callCognitiveResearch({action:'route', source:[0,0,0], target:[2,2,2]});
console.log(JSON.stringify({inspection: {
  cube: inspection.cube.shape, canonical_patterns: inspection.patterns.total,
}, composition, routing}, null, 2));
