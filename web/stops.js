/** The movement of the belt, without any drawing. Tested by web/stops.test.js. */
const HOLD = 0.62; // how much of each step a parcel stands still in the scanner

/** Where the belt is, from 0 to the last parcel, for a share of the scroll. It stops at each parcel. */
export function stopAt(part, count) {
	const step = part * (count - 1);
	const whole = Math.min(count - 2, Math.floor(step));
	const rest = Math.min(1, Math.max(0, (step - whole - HOLD / 2) / (1 - HOLD)));
	return whole + rest * rest * (3 - 2 * rest);
}
