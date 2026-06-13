import { useEffect } from "react";
import Mousetrap from "mousetrap";

interface KeyboardActions {
  onFocusSearch: () => void;
  onSubmitSearch: () => void;
  onSubmitAnswer: () => void;
  onNavigateGrid: (dir: "up" | "down" | "left" | "right") => void;
  onSelectFrame: () => void;
  onSearchSimilar: () => void;
  onTogglePreview: () => void;
  onTemporalPrev: () => void;
  onTemporalNext: () => void;
  onClearSelection: () => void;
  onUndoSubmit: () => void;
  onQuickSelect: (n: number) => void;
}

const isTypingTarget = (element: Element | null) => {
  if (!(element instanceof HTMLElement)) return false;
  return (
    element.tagName === "INPUT" ||
    element.tagName === "TEXTAREA" ||
    element.tagName === "SELECT" ||
    element.isContentEditable
  );
};

export default function useKeyboardShortcuts(
  actions: KeyboardActions,
  enabled = true,
) {
  useEffect(() => {
    const previousStopCallback = Mousetrap.prototype.stopCallback;
    Mousetrap.prototype.stopCallback = function (
      _e: KeyboardEvent,
      element: Element,
      combo: string,
    ) {
      if (
        combo === "ctrl+enter" ||
        combo === "mod+enter" ||
        combo === "esc" ||
        combo === "escape"
      ) {
        return false;
      }
      if (isTypingTarget(element)) return true;
      return false;
    };
    return () => {
      Mousetrap.prototype.stopCallback = previousStopCallback;
    };
  }, []);

  useEffect(() => {
    if (!enabled) return;

    const submitContextual = () => {
      if (document.activeElement?.id === "search-input") {
        actions.onSubmitSearch();
      } else {
        actions.onSubmitAnswer();
      }
    };

    const bindings: Array<[string | string[], (e?: KeyboardEvent) => void]> = [
      [["ctrl+enter", "mod+enter"], actions.onFocusSearch],
      ["/", actions.onFocusSearch],
      ["enter", submitContextual],
      ["up", () => actions.onNavigateGrid("up")],
      ["down", () => actions.onNavigateGrid("down")],
      ["left", () => actions.onNavigateGrid("left")],
      ["right", () => actions.onNavigateGrid("right")],
      ["space", actions.onSelectFrame],
      ["s", actions.onSearchSimilar],
      ["p", actions.onTogglePreview],
      ["[", actions.onTemporalPrev],
      ["]", actions.onTemporalNext],
      ["esc", actions.onClearSelection],
      ["ctrl+z", actions.onUndoSubmit],
    ];

    for (let i = 1; i <= 9; i += 1) {
      bindings.push([String(i), () => actions.onQuickSelect(i)]);
    }

    bindings.forEach(([combo, handler]) => {
      Mousetrap.bind(combo, (event) => {
        handler(event);
        return false;
      });
    });

    return () => {
      bindings.forEach(([combo]) => Mousetrap.unbind(combo));
    };
  }, [actions, enabled]);
}
