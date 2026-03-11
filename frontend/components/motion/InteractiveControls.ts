import { EventEmitter } from 'eventemitter3';
import * as THREE from 'three';
import { passiveEvent } from '../../utils/event';

export default class InteractiveControls extends EventEmitter {
	camera: THREE.Camera;
	el: HTMLElement | Window;
	plane: THREE.Plane;
	raycaster: THREE.Raycaster;
	mouse: THREE.Vector2;
	offset: THREE.Vector3;
	intersection: THREE.Vector3;
	objects: THREE.Object3D[];
	hovered: THREE.Object3D | null;
	selected: THREE.Object3D | null;
	isDown: boolean;
	private _enabled: boolean = false;
	rect?: { x: number; y: number; width: number; height: number; };
	intersectionData: THREE.Intersection | null = null;

	get enabled() { return this._enabled; }

	constructor(camera: THREE.Camera, el: HTMLElement) {
		super();
		this.camera = camera;
		this.el = el || window;
		this.plane = new THREE.Plane();
		this.raycaster = new THREE.Raycaster();
		this.mouse = new THREE.Vector2();
		this.offset = new THREE.Vector3();
		this.intersection = new THREE.Vector3();
		this.objects = [];
		this.hovered = null;
		this.selected = null;
		this.isDown = false;
		this.resize();
	}

	enable() {
		if (this.enabled) return;
		this.addListeners();
		this._enabled = true;
	}

	disable() {
		if (!this.enabled) return;
		this.removeListeners();
		this._enabled = false;
	}

	private handlerDown: (e: any) => void = () => {};
	private handlerMove: (e: any) => void = () => {};
	private handlerUp: (e: any) => void = () => {};
	private handlerLeave: (e: any) => void = () => {};

	addListeners() {
		this.handlerDown = this.onDown.bind(this);
		this.handlerMove = this.onMove.bind(this);
		this.handlerUp = this.onUp.bind(this);
		this.handlerLeave = this.onLeave.bind(this);

		this.el.addEventListener('touchstart', this.handlerDown, passiveEvent());
		this.el.addEventListener('touchmove', this.handlerMove, passiveEvent());
		this.el.addEventListener('touchend', this.handlerUp, passiveEvent());
		this.el.addEventListener('mousedown', this.handlerDown);
		this.el.addEventListener('mousemove', this.handlerMove);
		this.el.addEventListener('mouseup', this.handlerUp);
		if (this.el instanceof HTMLElement) {
			this.el.addEventListener('mouseleave', this.handlerLeave);
		}
	}

	removeListeners() {
		this.el.removeEventListener('touchstart', this.handlerDown);
		this.el.removeEventListener('touchmove', this.handlerMove);
		this.el.removeEventListener('touchend', this.handlerUp);
		this.el.removeEventListener('mousedown', this.handlerDown);
		this.el.removeEventListener('mousemove', this.handlerMove);
		this.el.removeEventListener('mouseup', this.handlerUp);
		if (this.el instanceof HTMLElement) {
			this.el.removeEventListener('mouseleave', this.handlerLeave);
		}
	}

	resize(x?: number, y?: number, width?: number, height?: number) {
		if (x || y || width || height) {
			this.rect = { x: x!, y: y!, width: width!, height: height! };
		} else if (this.el === window) {
			this.rect = { x: 0, y: 0, width: window.innerWidth, height: window.innerHeight };
		} else {
			const r = (this.el as HTMLElement).getBoundingClientRect();
			this.rect = { x: r.left, y: r.top, width: r.width, height: r.height };
		}
	}

	onMove(e: MouseEvent | TouchEvent) {
		const t = (e as TouchEvent).touches ? (e as TouchEvent).touches[0] : (e as MouseEvent);
		if (!t) return;
		const touch = { x: t.clientX, y: t.clientY };
		
		if (!this.rect) this.resize();
		if (!this.rect) return;

		this.mouse.x = ((touch.x - this.rect.x) / this.rect.width) * 2 - 1;
		this.mouse.y = -((touch.y - this.rect.y) / this.rect.height) * 2 + 1;

		this.raycaster.setFromCamera(this.mouse, this.camera);
		const intersects = this.raycaster.intersectObjects(this.objects);

		if (intersects.length > 0) {
			const object = intersects[0].object;
			this.intersectionData = intersects[0];
			this.plane.setFromNormalAndCoplanarPoint(this.camera.getWorldDirection(this.plane.normal), object.position);
			if (this.hovered !== object) {
				// FIX: Cast to 'any' to bypass typing issue with EventEmitter.
				(this as any).emit('interactive-out', { object: this.hovered });
				// FIX: Cast to 'any' to bypass typing issue with EventEmitter.
				(this as any).emit('interactive-over', { object });
				this.hovered = object;
			} else {
				// FIX: Cast to 'any' to bypass typing issue with EventEmitter.
				(this as any).emit('interactive-move', { object, intersectionData: this.intersectionData });
			}
		} else {
			this.intersectionData = null;
			if (this.hovered !== null) {
				// FIX: Cast to 'any' to bypass typing issue with EventEmitter.
				(this as any).emit('interactive-out', { object: this.hovered });
				this.hovered = null;
			}
		}
	}

	onDown(e: MouseEvent | TouchEvent) {
		this.isDown = true;
		this.onMove(e);
		// FIX: Cast to 'any' to bypass typing issue with EventEmitter.
		(this as any).emit('interactive-down', { object: this.hovered, previous: this.selected, intersectionData: this.intersectionData });
		this.selected = this.hovered;
		if (this.selected) {
			if (this.raycaster.ray.intersectPlane(this.plane, this.intersection)) {
				this.offset.copy(this.intersection).sub(this.selected.position);
			}
		}
	}

	onUp(e: MouseEvent | TouchEvent) {
		this.isDown = false;
		// FIX: Cast to 'any' to bypass typing issue with EventEmitter.
		(this as any).emit('interactive-up', { object: this.hovered });
	}

	onLeave(e: MouseEvent) {
		this.onUp(e);
		// FIX: Cast to 'any' to bypass typing issue with EventEmitter.
		(this as any).emit('interactive-out', { object: this.hovered });
		this.hovered = null;
	}
}
