<script>
  let live = true;
</script>
{#if live}
  <span class="badge"><span class="dot"></span>LIVE</span>
{/if}
<h2>It's not just a dashboard, it's your command center ✨</h2>
<style>
  .dot { animation: ping 1s infinite; }
  .card { backdrop-filter: blur(12px); }
</style>
