async function test() {
     let db= await fetch('https://pokeapi.co/api/v2/pokemon/ditto');
     let response= await  db.json();
     console.log(response)
      response.ability.map((pokamon)=>{console.log(pokamon.name)})

}
test();