// The pose a hero stays in after a beat, as the engine plays it. A pose of an action (arms up, a scream, a point, a
// fright with the hands: posehold.ts ACTION_POSES) is a moment: the engine puts the hero back in the pose he had
// before when the action is over. A stager that keeps the last pose of the script took the hero for standing after
// his howl (video 3 s12, 4 Dec 2026: JJ sat on the ground, howled in scream_arms_up in beat 7 and sat again; in beat 9
// the face lens was aimed over a standing head, look y 10.11 instead of 8.91, and only his crown was in the frame).
//
//   import { poseAfter } from '../../tools/actionpose.mjs';
//   poseOf[who] = poseAfter(poseOf[who], lastPose);
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const hold = await import(pathToFileURL(path.join(HERE, '..', '..', 'sancho-engine', 'packages', 'backends', 'own', 'src', 'posehold.ts')).href);

/** whether the engine puts a hero back after this pose (arms up, a point, a fright with the hands) */
export const isActionPose = (pose) => hold.isActionPose(pose);

/** the pose a hero stands in after a beat that set or acted `pose`: the one before for a pose of an action */
export const poseAfter = (before, pose) => (pose && !hold.isActionPose(pose) ? pose : before);
