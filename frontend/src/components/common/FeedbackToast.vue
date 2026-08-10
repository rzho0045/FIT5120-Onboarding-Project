<script setup>
// A shared live region gives consistent, accessible feedback across all views.
defineProps({
  message: { type: String, default: '' },
})
</script>

<template>
  <p v-if="message" class="feedback-toast" aria-live="polite">{{ message }}</p>
</template>

<style scoped>
.feedback-toast {
  position: fixed;
  left: 50%;
  bottom: 24px;
  z-index: 50;
  width: max-content;
  max-width: calc(100% - 32px);
  margin: 0;
  padding: 10px 16px;
  border-radius: 999px;
  transform: translateX(-50%);
  color: white;
  background: #223c39;
  box-shadow: 0 8px 24px rgba(24, 58, 56, 0.2);
  font-size: 10px;
  font-weight: 700;
  text-align: center;
}
</style>
