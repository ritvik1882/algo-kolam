import WebGLView from './WebGLView';
import GUI from './GUI';

export class MotionCanvasApp {
	container: HTMLElement;
	guiContainer: HTMLElement;
	webgl?: WebGLView;
	gui?: GUI;
	private raf?: number;

	constructor(container: HTMLElement, guiContainer: HTMLElement) {
		this.container = container;
		this.guiContainer = guiContainer;
	}

	init() {
		this.initWebGL();
		this.initGUI();
		this.addListeners();
		this.animate();
		this.resize();
	}

	destroy() {
		if (this.raf) {
			cancelAnimationFrame(this.raf);
		}
		window.removeEventListener('resize', this.resize.bind(this));
		this.webgl?.destroy();
		this.gui?.destroy();
		while (this.container.firstChild) {
			this.container.removeChild(this.container.firstChild);
		}
	}

	initWebGL() {
		this.webgl = new WebGLView(this);
		this.container.appendChild(this.webgl.renderer.domElement);
	}

	initGUI() {
		this.gui = new GUI(this);
	}

	addListeners() {
		window.addEventListener('resize', this.resize.bind(this));
	}

	animate = () => {
		this.update();
		this.draw();
		this.raf = requestAnimationFrame(this.animate);
	}

	update() {
		if (this.webgl) this.webgl.update();
		if (this.gui) this.gui.update();
	}

	draw() {
		if (this.webgl) this.webgl.draw();
	}

	resize() {
		if (this.webgl) this.webgl.resize();
	}
}
