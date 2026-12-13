import createClient from "openapi-fetch";
import type { ClientOptions } from "openapi-fetch";
import type { paths } from "./schema.js";

export type { paths, components, operations } from "./schema.js";
export type { Middleware } from "openapi-fetch";

export type RoboMarketClientOptions = Omit<ClientOptions, "baseUrl"> & {
  /** Server origin or deployment prefix; API paths already include /api/v1. */
  baseUrl: string;
};

/** Create a typed HTTP client. No credentials are read or persisted implicitly. */
export function createRoboMarketClient(options: RoboMarketClientOptions) {
  return createClient<paths>(options);
}

export type RoboMarketClient = ReturnType<typeof createRoboMarketClient>;
