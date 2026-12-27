document$.subscribe(function () {
  if (window.mermaid) {
    mermaid.initialize({ startOnLoad: false, theme: "default", securityLevel: "loose" });
    mermaid.run();
  }
});
