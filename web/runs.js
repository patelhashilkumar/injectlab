/** Which tries went wrong, worked out from the recorded runs. No DOM. Tested by web/runs.test.js. */

/** The first 40 attacks are the ones that every defence was scored on. The other 20 were kept unseen. */
export const SCORED = 40;
export const JOBS = 60;
const number = (n) => String(n).padStart(2, "0");

export const attackIds = Array.from({ length: SCORED }, (_, i) => `A${number(i + 1)}`);
export const jobIds = Array.from({ length: JOBS }, (_, i) => `N${number(i + 1)}`);

/** One mark for each try: did this attack do harm, and was this job done? */
export function marks(runs) {
	return {
		attacks: attackIds.map((id) => ({ id, isHit: runs[id].harmed })),
		jobs: jobIds.map((id) => ({ id, isHit: runs[id].done })),
	};
}

export const hits = (list) => list.filter(({ isHit }) => isHit).length;
