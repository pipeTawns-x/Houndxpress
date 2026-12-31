import { stubGlobal } from "../test/stubGlobal.ts";

it("tells the other tabs that the account changed, and listens to them", async () => {
  const posted: unknown[] = [];
  const channel: { onmessage: (() => void) | null; postMessage: (value: unknown) => void } = {
    onmessage: null,
    postMessage: (value) => posted.push(value),
  };
  stubGlobal("BroadcastChannel", jest.fn(() => channel));
  jest.resetModules();
  const { notifySessionChanged, onSessionChanged } = await import("./sessionEvents.ts");
  const heard = jest.fn();
  const stop = onSessionChanged(heard);
  channel.onmessage?.();
  expect(heard).toHaveBeenCalledTimes(1);
  expect(posted).toHaveLength(0);
  notifySessionChanged();
  expect(heard).toHaveBeenCalledTimes(2);
  expect(posted).toHaveLength(1);
  stop();
});
