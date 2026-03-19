import { useEffect, useRef, useCallback, useState } from "react";
import type { PriceUpdate, PriceMap, ConnectionStatus } from "@/types";

const MAX_HISTORY = 100;

export function useSSE() {
  const [prices, setPrices] = useState<PriceMap>({});
  const [connectionStatus, setConnectionStatus] =
    useState<ConnectionStatus>("disconnected");
  const eventSourceRef = useRef<EventSource | null>(null);
  const pricesRef = useRef<PriceMap>({});

  const handleMessage = useCallback((event: MessageEvent) => {
    try {
      const parsed: Record<string, PriceUpdate> = JSON.parse(event.data);
      const now = Date.now();

      for (const [ticker, update] of Object.entries(parsed)) {
        pricesRef.current = {
          ...pricesRef.current,
          [ticker]: {
            price: update.price,
            prevPrice: update.prev_price,
            direction: update.direction,
            timestamp: update.timestamp,
            history: [
              ...(pricesRef.current[ticker]?.history || []).slice(
                -(MAX_HISTORY - 1)
              ),
              { time: now, price: update.price },
            ],
          },
        };
      }
      setPrices({ ...pricesRef.current });
    } catch {
      // ignore malformed messages
    }
  }, []);

  useEffect(() => {
    const es = new EventSource("/api/stream/prices");
    eventSourceRef.current = es;

    es.onopen = () => setConnectionStatus("connected");
    es.onmessage = handleMessage;
    es.onerror = () => {
      if (es.readyState === EventSource.CONNECTING) {
        setConnectionStatus("reconnecting");
      } else {
        setConnectionStatus("disconnected");
      }
    };

    return () => {
      es.close();
      eventSourceRef.current = null;
    };
  }, [handleMessage]);

  return { prices, connectionStatus };
}
