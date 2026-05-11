import { useEffect, useRef, useCallback } from 'react';

export const useWebSocket = (eventHandlers = {}) => {
  const wsRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);
  const isManualCloseRef = useRef(false);
  const heartbeatRef = useRef(null);
  const pollingIntervalRef = useRef(null);
  const reconnectCountRef = useRef(0);
  const debounceTimersRef = useRef({});
  const MAX_RECONNECT_ATTEMPTS = 3;
  const eventHandlersRef = useRef(eventHandlers);

  useEffect(() => {
    eventHandlersRef.current = eventHandlers;
  }, [eventHandlers]);

  const stopHeartbeat = useCallback(() => {
    if (heartbeatRef.current) {
      clearInterval(heartbeatRef.current);
      heartbeatRef.current = null;
    }
  }, []);

  const startPollingFallback = useCallback(() => {
    if (pollingIntervalRef.current) return;

    console.log("启动降级轮询，间隔 60 秒");
    pollingIntervalRef.current = setInterval(() => {
      const handlers = eventHandlersRef.current;
      const keys = Object.keys(handlers);
      if (keys.length > 0) {
        const firstKey = keys[0];
        if (typeof handlers[firstKey] === 'function') {
          handlers[firstKey]();
        }
      }
    }, 60000);
  }, []);

  const debouncedHandler = useCallback((eventType, data) => {
    const DEBOUNCE_MS = 1000;
    if (debounceTimersRef.current[eventType]) {
      clearTimeout(debounceTimersRef.current[eventType]);
    }
    debounceTimersRef.current[eventType] = setTimeout(() => {
      if (eventHandlersRef.current[eventType]) {
        eventHandlersRef.current[eventType](data);
      }
      delete debounceTimersRef.current[eventType];
    }, DEBOUNCE_MS);
  }, []);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    isManualCloseRef.current = false;
    const protocol = window.location.protocol === "https:" ? "wss" : "ws";
    const hostname = window.location.hostname;
    const frontendPort = window.location.port;
    const isDevPort = ["3000", "5173", "5174", "4173"].includes(frontendPort);
    const wsPort = isDevPort ? "8000" : (frontendPort || (protocol === "wss" ? "443" : "80"));
    const wsUrl = `${protocol}://${hostname}:${wsPort}/ws?client_id=anonymous`;

    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      console.log("WebSocket 已连接");
      reconnectCountRef.current = 0;

      if (pollingIntervalRef.current) {
        clearInterval(pollingIntervalRef.current);
        pollingIntervalRef.current = null;
        console.log("已停止降级轮询");
      }

      if (heartbeatRef.current) clearInterval(heartbeatRef.current);
      heartbeatRef.current = setInterval(() => {
        if (wsRef.current?.readyState === WebSocket.OPEN) {
          wsRef.current.send("ping");
        }
      }, 60000);
    };

    ws.onmessage = (event) => {
      try {
        if (event.data === "pong") return;

        const message = JSON.parse(event.data);
        const { event: eventType, data } = message;
        debouncedHandler(eventType, data);
      } catch (e) {
        console.error("WebSocket 消息解析失败:", e);
      }
    };

    ws.onclose = () => {
      wsRef.current = null;
      stopHeartbeat();

      if (!isManualCloseRef.current) {
        reconnectCountRef.current++;

        if (reconnectCountRef.current <= MAX_RECONNECT_ATTEMPTS) {
          console.log(`WebSocket已断开，${reconnectCountRef.current}/${MAX_RECONNECT_ATTEMPTS} 次重连中...`);
          reconnectTimeoutRef.current = setTimeout(connect, 5000);
        } else {
          console.log("WebSocket重连失败，启动降级轮询");
          startPollingFallback();
        }
      }
    };

    ws.onerror = () => {
      console.log("WebSocket 错误");
    };
  }, [stopHeartbeat, startPollingFallback, debouncedHandler]);

  useEffect(() => {
    connect();
    return () => {
      isManualCloseRef.current = true;
      stopHeartbeat();
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
        reconnectTimeoutRef.current = null;
      }
      if (pollingIntervalRef.current) {
        clearInterval(pollingIntervalRef.current);
        pollingIntervalRef.current = null;
      }
      Object.values(debounceTimersRef.current).forEach(timer => clearTimeout(timer));
      debounceTimersRef.current = {};
    };
  }, [connect, stopHeartbeat]);

  return { ws: wsRef.current };
};
