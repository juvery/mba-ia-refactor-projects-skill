const express = require('express');
const asyncHandler = require('../middlewares/asyncHandler');

module.exports = (controller, requireAdmin) => {
  const router = express.Router();

  router.delete('/api/users/:id', requireAdmin, asyncHandler(async (req, res) => {
    await controller.deleteUser(req.params.id);
    res.json({ msg: 'Usuário deletado' });
  }));

  return router;
};
