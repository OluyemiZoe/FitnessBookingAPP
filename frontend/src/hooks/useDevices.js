import { fitnessService } from "../services/fitnessService";
import { useAsyncData } from "./useAsyncData";

export function useDevices() {
  const result = useAsyncData(() => fitnessService.devices(), []);

  return { ...result, devices: result.data || [] };
}
