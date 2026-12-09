<template>
  <section class="hero">
    <span class="eyebrow">// 01 — OVERVIEW</span>
    <h1>Supercharge your workflow 🚀</h1>
    <p v-if="ready">Trusted by 10,000+ teams. Built with Vue and Tailwind.</p>
    <button disabled>Select a file to upload</button>
  </section>
</template>
<script setup>
const ready = true
</script>
<style scoped>
.eyebrow { font-family: "JetBrains Mono", monospace; font-size: 12px; letter-spacing: .2em; text-transform: uppercase; }
.hero { background: linear-gradient(135deg, #6366f1, #8b5cf6); }
</style>
