
export enum KolamShape {
  SQUARE = 'square',
  CIRCLE = 'circle',
  RECTANGLE = 'rectangle'
}

export enum KolamType {
  DOTTED = 'dotted',
  LINES = 'lines'
}

export interface KolamSettings {
  shape: KolamShape;
  type: KolamType;
  complexity: number;
  color: string;
}
