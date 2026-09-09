import { Tester } from "@/components/Tester";
import { getPublicConfigStatus } from "@/lib/lingxing";

export default function Home() {
  const status = getPublicConfigStatus();
  return (
    <div className="h-full">
      <Tester initialStatus={status} />
    </div>
  );
}
