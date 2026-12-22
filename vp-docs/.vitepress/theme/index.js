import DefaultTheme from 'vitepress/theme'
import { h, defineComponent, ref, onMounted } from 'vue'
import './style.css'

const sizes = [{value:'normal',label:'标准',px:17},{value:'large',label:'大字',px:20},{value:'extra',label:'特大',px:23}]
const ReaderControls = defineComponent({
  setup() {
    const chosen = ref('normal')
    const apply = value => {
      const size = sizes.find(s => s.value === value) || sizes[0]
      chosen.value = size.value
      document.documentElement.style.setProperty('--reading-font-size', size.px+'px')
      try { localStorage.setItem('prison-art-reading-size',size.value) } catch {}
    }
    onMounted(() => {
      try { apply(localStorage.getItem('prison-art-reading-size')) } catch { apply('normal') }
    })
    return () => h('div',{class:'reading-controls',role:'group','aria-label':'阅读字号'},[
      h('span','阅读字号'),
      ...sizes.map(size=>h('button',{type:'button','aria-pressed':chosen.value===size.value,onClick:()=>apply(size.value)},size.label))
    ])
  }
})

export default {
  extends: DefaultTheme,
  Layout() {
    return h(DefaultTheme.Layout,null,{'doc-before':()=>h(ReaderControls)})
  },
  enhanceApp({ router }) {
    if (typeof window !== 'undefined') {
      const bar = document.createElement('div')
      bar.id = 'reading-progress'
      bar.setAttribute('aria-hidden','true')
      document.body.appendChild(bar)
      const update = () => {
        const height = document.documentElement.scrollHeight-window.innerHeight
        bar.style.width = (height>0?Math.max(0,Math.min(100,window.scrollY/height*100)):0)+'%'
      }
      window.addEventListener('scroll',update,{passive:true})
      window.addEventListener('resize',update)
      const previous = router.onAfterRouteChanged
      router.onAfterRouteChanged = async to => {
        if(previous) await previous(to)
        requestAnimationFrame(update)
      }
      requestAnimationFrame(update)
    }
  },
}
