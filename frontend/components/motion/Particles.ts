import * as THREE from 'three';
import gsap, { Power2 } from "gsap";
import WebGLView from './WebGLView';
import TouchTexture from './TouchTexture';
import { vertexShader } from './shaders/particle.vert';
import { fragmentShader } from './shaders/particle.frag';

export default class Particles {
	webgl: WebGLView;
	container: THREE.Object3D;
	texture?: THREE.Texture;
	width: number = 0;
	height: number = 0;
	numPoints: number = 0;
	object3D?: THREE.Mesh;
	touch?: TouchTexture;
	hitArea?: THREE.Mesh;
	handlerInteractiveMove?: (e: any) => void;
    isInitialized: boolean = false;

	constructor(webgl: WebGLView) {
		this.webgl = webgl;
		this.container = new THREE.Object3D();
	}

	init(src: string) {
        this.isInitialized = false;
		const loader = new THREE.TextureLoader();

		loader.load(src, (texture) => {
			this.texture = texture;
			this.texture.minFilter = THREE.LinearFilter;
			this.texture.magFilter = THREE.LinearFilter;
			this.texture.generateMipmaps = false;

			this.width = texture.image.width;
			this.height = texture.image.height;

			this.initPoints(true);
			this.initHitArea();
			this.initTouch();
			this.resize();
			this.show();
            this.isInitialized = true;
		}, undefined, (error) => {
			console.error('Particles: Error loading texture:', src, error);
		});
	}

	initPoints(discard: boolean) {
		this.numPoints = this.width * this.height;
		const maxParticles = 100000;
		const sampleStride = Math.max(1, Math.ceil(this.numPoints / maxParticles));
		let numVisible = this.numPoints;
		let threshold = 30;
		let originalColors: Float32Array | undefined;

		if (discard) {
			numVisible = 0;
			const img = this.texture!.image;
			const canvas = document.createElement('canvas');
			const ctx = canvas.getContext('2d')!;
			canvas.width = this.width;
			canvas.height = this.height;
			ctx.scale(1, -1);
			ctx.drawImage(img, 0, 0, this.width, this.height * -1);
			const imgData = ctx.getImageData(0, 0, canvas.width, canvas.height);
			originalColors = Float32Array.from(imgData.data);
			for (let i = 0; i < this.numPoints; i += sampleStride) {
				if (originalColors[i * 4 + 0] > threshold) numVisible++;
			}
		} else {
			numVisible = Math.ceil(this.numPoints / sampleStride);
		}

		const uniforms = {
			uTime: { value: 0 },
			uRandom: { value: 1.0 },
			uDepth: { value: 2.0 },
			uSize: { value: 0.0 },
			uTextureSize: { value: new THREE.Vector2(this.width, this.height) },
			uTexture: { value: this.texture },
			uTouch: { value: null },
		};

		const material = new THREE.RawShaderMaterial({
			uniforms,
			vertexShader: vertexShader,
			fragmentShader: fragmentShader,
			depthTest: false,
			transparent: true,
		});

		const geometry = new THREE.InstancedBufferGeometry();
		const positions = new THREE.BufferAttribute(new Float32Array(4 * 3), 3);
		positions.setXYZ(0, -0.5, 0.5, 0.0);
		positions.setXYZ(1, 0.5, 0.5, 0.0);
		positions.setXYZ(2, -0.5, -0.5, 0.0);
		positions.setXYZ(3, 0.5, -0.5, 0.0);
		geometry.setAttribute('position', positions);

		const uvs = new THREE.BufferAttribute(new Float32Array(4 * 2), 2);
		// FIX: Use setXY for 2D vectors (UVs) instead of setXYZ. The setXYZ method expects 4 arguments (index, x, y, z), but was called with 3. setXY correctly takes 3 (index, x, y).
		uvs.setXY(0, 0.0, 0.0);
		uvs.setXY(1, 1.0, 0.0);
		uvs.setXY(2, 0.0, 1.0);
		uvs.setXY(3, 1.0, 1.0);
		geometry.setAttribute('uv', uvs);

		geometry.setIndex(new THREE.BufferAttribute(new Uint16Array([0, 2, 1, 2, 3, 1]), 1));

		const indices = new Float32Array(numVisible);
		const offsets = new Float32Array(numVisible * 3);
		const angles = new Float32Array(numVisible);

		for (let i = 0, j = 0; i < this.numPoints; i += sampleStride) {
			if (discard && originalColors && originalColors[i * 4 + 0] <= threshold) continue;
			offsets[j * 3 + 0] = i % this.width;
			offsets[j * 3 + 1] = Math.floor(i / this.width);
			indices[j] = i;
			angles[j] = Math.random() * Math.PI;
			j++;
		}

		geometry.setAttribute('pindex', new THREE.InstancedBufferAttribute(indices, 1, false));
		geometry.setAttribute('offset', new THREE.InstancedBufferAttribute(offsets, 3, false));
		geometry.setAttribute('angle', new THREE.InstancedBufferAttribute(angles, 1, false));

		this.object3D = new THREE.Mesh(geometry, material);
		this.container.add(this.object3D);
	}

	initTouch() {
		if (!this.touch) this.touch = new TouchTexture(this);
		(this.object3D!.material as THREE.RawShaderMaterial).uniforms.uTouch.value = this.touch.texture;
	}

	initHitArea() {
		const geometry = new THREE.PlaneGeometry(this.width, this.height, 1, 1);
		const material = new THREE.MeshBasicMaterial({ color: 0xFFFFFF, wireframe: true, depthTest: false });
		material.visible = false;
		this.hitArea = new THREE.Mesh(geometry, material);
		this.container.add(this.hitArea);
	}

	addListeners() {
		this.handlerInteractiveMove = this.onInteractiveMove.bind(this);
		// FIX: Cast to 'any' to bypass typing issue with EventEmitter.
		(this.webgl.interactive as any).addListener('interactive-move', this.handlerInteractiveMove);
		this.webgl.interactive.objects.push(this.hitArea!);
		this.webgl.interactive.enable();
	}

	removeListeners() {
		if (!this.handlerInteractiveMove) return;
		// FIX: Cast to 'any' to bypass typing issue with EventEmitter.
		(this.webgl.interactive as any).removeListener('interactive-move', this.handlerInteractiveMove);
		const index = this.webgl.interactive.objects.findIndex(obj => obj === this.hitArea);
		if (index > -1) this.webgl.interactive.objects.splice(index, 1);
		this.webgl.interactive.disable();
	}

	update(delta: number) {
		if (!this.object3D) return;
		if (this.touch) this.touch.update();
		(this.object3D.material as THREE.RawShaderMaterial).uniforms.uTime.value += delta;
	}

	show(time = 1.0) {
		if (!this.object3D) return;
		const uniforms = (this.object3D.material as THREE.RawShaderMaterial).uniforms;
		const gui = this.webgl.app.gui;

		const targetSize = gui ? gui.particlesSize : uniforms.uSize.value;
		const targetRandom = gui ? gui.particlesRandom : uniforms.uRandom.value;
		const targetDepth = gui ? gui.particlesDepth : uniforms.uDepth.value;

		uniforms.uRandom.value = targetRandom;
		uniforms.uDepth.value = targetDepth;
		uniforms.uSize.value = 0.0;

		gsap.to(uniforms.uSize, { duration: time, value: targetSize });
		this.addListeners();
		if (gui) gui.onTouchChange();
	}

	hide(_destroy: boolean, time = 0.8) {
		return new Promise<void>((resolve) => {
			if (!this.object3D) {
				if (_destroy) this.destroy();
				resolve();
				return;
			}
			const uniforms = (this.object3D.material as THREE.RawShaderMaterial).uniforms;
			gsap.to(uniforms.uRandom, { duration: time, value: 5.0, onComplete: () => {
				if (_destroy) this.destroy();
				resolve();
			}});
			gsap.to(uniforms.uDepth, { duration: time, value: -20.0, ease: Power2.easeIn });
			gsap.to(uniforms.uSize, { duration: time * 0.8, value: 0.0 });
			this.removeListeners();
		});
	}

	destroy() {
        this.isInitialized = false;
		if (this.object3D) {
			this.object3D.parent?.remove(this.object3D);
			this.object3D.geometry.dispose();
			(this.object3D.material as THREE.Material).dispose();
			this.object3D = undefined;
		}

		if (this.hitArea) {
			this.hitArea.parent?.remove(this.hitArea);
			this.hitArea.geometry.dispose();
			(this.hitArea.material as THREE.Material).dispose();
			this.hitArea = undefined;
		}
	}

	resize() {
		if (!this.object3D || !this.hitArea) return;
		const scale = (this.webgl.fovHeight - this.webgl.gutter * 2) / this.height;
		this.object3D.scale.set(scale, scale, 1);
		this.hitArea.scale.set(scale, scale, 1);
		this.container.position.set(0, 0, 0);
	}

	onInteractiveMove(e: any) {
		const uv = e.intersectionData.uv;
		if (this.touch) this.touch.addTouch(uv);
	}
}
