import { setupServer } from "msw/node";

import { MockState, initialState, makeHandlers } from "../mocks/handlers";

export function makeServer(): { server: ReturnType<typeof setupServer>; state: MockState } {
  const state: MockState = { ...initialState, pending: [], decisions: [] };
  const server = setupServer(...makeHandlers(state));
  return { server, state };
}
