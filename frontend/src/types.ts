export interface Sensor {
    id: number;
    name: string;
    value: number;
    status: 'normal' | 'warning';
  }