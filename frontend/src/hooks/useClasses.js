import { classService } from "../services/classService";
import { useAsyncData } from "./useAsyncData";

export function useClasses() {
  const result = useAsyncData(() => classService.list(), []);

  return { ...result, classes: result.data || [] };
}
