import { useEffect, useRef, useCallback } from 'react';

export const useWebSocket = (eventHandlers = {}) => {
  const wsRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);
  const isManualCloseRef = useRef(false);
  const heartbeatRef = useRef(null);
  const pollingIntervalRef = useRef(null);
  const reconnectCountRef = useRef(0);
  const MAX_RECONNECT_ATTEMPTS = 3;
  const eventHandlersRef = useRef(eventHandlers);

  // 更新事件处理器引用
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

    console.log("启动降级轮询，间隔 30 秒");
    pollingIntervalRef.current = setInterval(() => {
      Object.values(eventHandlersRef.current).forEach(handler => {
        if (typeof handler === 'function') {
          handler();
        }
      });
    }, 30000);
  }, []);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    isManualCloseRef.current = false;
    const protocol = window.location.protocol === "https:" ? "wss" : "ws";
    const wsHost = window.location.hostname === "localhost" ? "localhost:8000" : window.location.host;
    const wsUrl = `${protocol}://${wsHost}/ws?client_id=anonymous`;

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

      // 启动心跳：每 60 秒发送一次 ping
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
        if (eventHandlersRef.current[eventType]) {
          eventHandlersRef.current[eventType](data);
        }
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
  }, [stopHeartbeat, startPollingFallback]);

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
    };
  }, [connect, stopHeartbeat]);

  return { ws: wsRef.current };
};