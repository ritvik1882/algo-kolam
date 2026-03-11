let alreadyTested = false;
let passiveSupported = false;

const isSupported = () => {
	if (alreadyTested) return passiveSupported;
	alreadyTested = true;

	try {
		const opts = Object.defineProperty({}, 'passive', {
			get: () => {
				passiveSupported = true;
			}
		});
		window.addEventListener('test', () => {}, opts);
		window.removeEventListener('test', () => {}, opts);
	} catch (e) {
		passiveSupported = false;
	}
	return passiveSupported;
};

export const passiveEvent = (): { passive: true } | false => {
	return isSupported() ? { passive: true } : false;
};
