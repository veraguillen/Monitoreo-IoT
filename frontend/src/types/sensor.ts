export interface Sensor {
  id: string;
  name: string;
  value: number;
  status: string;
  battery: number;
  signal: number;
  unit: string;
  lastUpdate: string;
  minValue: number;
  maxValue: number;
  historicalData: Array<{
    timestamp: string;
    value: string;
  }>;
}
