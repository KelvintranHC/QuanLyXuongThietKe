import { bindings, defineConfig } from "cf/config";
import * as entrypoint from "./worker.js" with { type: "cf-worker" };

const serviceId = process.env.XUONG_VPC_SERVICE_ID;
const publicHost = process.env.XUONG_PUBLIC_HOST;
if (!serviceId || !publicHost) {
  throw new Error("Set XUONG_VPC_SERVICE_ID and XUONG_PUBLIC_HOST before deploy.");
}

export default defineConfig({
  worker: {
    name: "quanlyxuong",
    entrypoint,
    compatibilityDate: "2026-12-14",
    env: {
      XUONG_ORIGIN: bindings.vpcService({ id: serviceId }),
      XUONG_PUBLIC_HOST: bindings.text(publicHost),
    },
  },
});
