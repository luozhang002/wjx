export function canonicalGatewayString(input: {
  timestamp: string;
  nonce: string;
  method: string;
  path: string;
  body: string;
}): string {
  return [
    input.timestamp,
    input.nonce,
    input.method.toUpperCase(),
    input.path,
    input.body,
  ].join("\n");
}
