import {ReactNode,useEffect,useRef} from 'react'
import {X} from 'lucide-react'

export function Modal({title,children,close,wide=false,locked=false}:{title:string;children:ReactNode;close:()=>void;wide?:boolean;locked?:boolean}){
  const dialog=useRef<HTMLDialogElement>(null)
  useEffect(()=>{dialog.current?.showModal()},[])
  return <dialog ref={dialog} className={wide?'wide':''} onCancel={event=>{event.preventDefault();if(!locked)close()}}>
    <header><h2>{title}</h2><button className="icon" aria-label="关闭" disabled={locked} onClick={close}><X/></button></header>
    <section>{children}</section>
  </dialog>
}
