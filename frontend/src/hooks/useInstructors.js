import { useMemo } from "react";

import { userService } from "../services/userService";
import { useAsyncData } from "./useAsyncData";

export function useInstructors() {
  const result = useAsyncData(() => userService.instructors(), []);

  const instructors = result.data || [];

  const byId = useMemo(
    () => Object.fromEntries(instructors.map((item) => [item.id, item])),
    [instructors]
  );

  return { ...result, instructors, byId };
}
