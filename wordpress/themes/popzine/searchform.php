<form role="search" method="get" class="pz-search-form" action="<?php echo esc_url(home_url('/')); ?>">
  <label for="pz-search-input">Cerca su Gen-Zone</label>
  <div class="pz-search-row"><input id="pz-search-input" type="search" name="s" placeholder="Artisti, trend, moda, quiz..." value="<?php echo esc_attr(get_search_query()); ?>" required><button type="submit">Cerca</button></div>
</form>
