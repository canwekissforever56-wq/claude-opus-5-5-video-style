// Load in the project's local QA harness. render(i) must await actual frame completion.
window.captureQA = async function (canvas, fps, seconds, render, emit) {
  await document.fonts.ready;
  const sampler = document.createElement("canvas");
  sampler.width = 160;
  sampler.height = Math.max(1, Math.round(160 * canvas.height / canvas.width));
  const ctx = sampler.getContext("2d", {willReadFrequently:true});
  let previous;
  const count = Math.ceil(fps * seconds - 1e-8);
  for (let i = 0; i < count; i++) {
    const metrics = await render(i);
    ctx.clearRect(0,0,sampler.width,sampler.height);
    ctx.drawImage(canvas,0,0,sampler.width,sampler.height);
    const pixels = ctx.getImageData(0,0,sampler.width,sampler.height).data;
    let diff = 0;
    if (previous) for (let j=0;j<pixels.length;j++) diff += Math.abs(pixels[j]-previous[j]);
    await emit({...metrics,frame:i,delta:diff/(255*pixels.length)}, canvas);
    previous = pixels;
  }
};
